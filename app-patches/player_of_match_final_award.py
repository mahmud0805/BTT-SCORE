from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
repo = root / "app/src/main/java/com/bttscore/app/FirebaseRepository.kt"

s = main.read_text(encoding="utf-8")
anchor = '''        Text("LIVE PLAYER RATINGS", fontWeight = FontWeight.Bold, color = ElectricBlue)
'''
ui = '''        if (match.status.equals("Completed", true)) {
            var finalPotmId by remember(match.id) { mutableStateOf<Long?>(null) }
            var finalPotmName by remember(match.id) { mutableStateOf<String?>(null) }
            var finalPotmLoaded by remember(match.id) { mutableStateOf(false) }
            var finalPotmMessage by remember(match.id) { mutableStateOf("") }
            LaunchedEffect(match.id) {
                firebase.loadFinalPlayerOfMatch(match.id,
                    onResult = { id, name -> finalPotmId = id; finalPotmName = name; finalPotmLoaded = true },
                    onError = { finalPotmMessage = it; finalPotmLoaded = true })
            }
            if (finalPotmLoaded && finalPotmId != null) {
                Card(colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(16.dp)) {
                    Column(Modifier.fillMaxWidth().padding(14.dp)) {
                        Text("🏆 PLAYER OF THE MATCH", color = Color(0xFFFFD166), fontWeight = FontWeight.Bold)
                        Text(finalPotmName ?: "Player #$finalPotmId", color = Color.White, fontWeight = FontWeight.Bold)
                    }
                }
            } else if (finalPotmLoaded && !readOnly) {
                val eligibleIds = (match.startingXI + match.substitutes).distinct()
                val candidates = if (eligibleIds.isNotEmpty()) players.filter { it.id in eligibleIds }
                    else players.filter { p -> events.any { it.playerName.equals(p.name, true) } }
                var totals by remember(match.id) { mutableStateOf<Map<Long, Int>>(emptyMap()) }
                var totalsLoaded by remember(match.id) { mutableStateOf(false) }
                LaunchedEffect(match.id) {
                    firebase.loadPlayerOfMatchVoteSummary(match.id,
                        onResult = { totals = it; totalsLoaded = true },
                        onError = { finalPotmMessage = it; totalsLoaded = true })
                }
                val opponentGoals = events.count { it.eventType.equals("Opponent Goal", true) || it.eventType.equals("Own Goal", true) }
                val ranked = candidates.map { player ->
                    val rating = calculateAutomaticPlayerRating(player, events.filter { it.playerName.equals(player.name, true) }, opponentGoals)
                    Triple(player, rating, totals[player.id] ?: 0)
                }.sortedWith(compareByDescending<Triple<Player, Int, Int>> { it.third }.thenByDescending { it.second })
                Card(colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(16.dp)) {
                    Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                        Text("POTM FINAL SELECTION • ADMIN", color = ElectricBlue, fontWeight = FontWeight.Bold)
                        Text("Review performance rating and community votes, then confirm the official award.", color = Color.LightGray, fontSize = 11.sp)
                        if (!totalsLoaded) Text("Loading vote totals…", color = Color.LightGray, fontSize = 12.sp)
                        else ranked.forEach { row ->
                            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                                Column(Modifier.weight(1f)) {
                                    Text("#\${row.first.number} \${row.first.name}", color = Color.White, fontSize = 12.sp)
                                    Text("Rating \${formatPlayerRating(row.second)} • \${row.third} votes", color = Color.LightGray, fontSize = 10.sp)
                                }
                                Button(onClick = {
                                    firebase.saveFinalPlayerOfMatch(match.id, row.first.id, row.first.name, row.second, row.third,
                                        onDone = { finalPotmId = row.first.id; finalPotmName = row.first.name; finalPotmMessage = "Official POTM saved." },
                                        onError = { finalPotmMessage = it })
                                }, enabled = totalsLoaded) { Text("SELECT") }
                            }
                        }
                        if (finalPotmMessage.isNotBlank()) Text(finalPotmMessage, color = ElectricBlue, fontSize = 11.sp)
                    }
                }
            } else if (finalPotmLoaded && finalPotmMessage.isNotBlank()) {
                Text(finalPotmMessage, color = Color.LightGray, fontSize = 11.sp)
            }
        }
'''
if anchor not in s: raise SystemExit("POTM final selection UI anchor missing")
s = s.replace(anchor, ui + anchor, 1)
main.write_text(s, encoding="utf-8")

r = repo.read_text(encoding="utf-8")
marker = '''    fun listenMatchEvents(onData: (List<MatchEvent>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
'''
methods = '''    fun loadPlayerOfMatchVoteSummary(matchId: Long, onResult: (Map<Long, Int>) -> Unit, onError: (String) -> Unit) {
        if (auth.currentUser == null) { onError("Sign-in is not ready."); return }
        db.collection("votes").whereEqualTo("matchId", matchId.toString()).get()
            .addOnSuccessListener { snapshot ->
                onResult(snapshot.documents.mapNotNull { it.getString("playerId")?.toLongOrNull() }.groupingBy { it }.eachCount())
            }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not load POTM vote totals.") }
    }

    fun loadFinalPlayerOfMatch(matchId: Long, onResult: (Long?, String?) -> Unit, onError: (String) -> Unit) {
        db.collection("potmAwards").document(matchId.toString()).get()
            .addOnSuccessListener { doc ->
                onResult(doc.getLong("playerId"), doc.getString("playerName"))
            }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not load final POTM award.") }
    }

    fun saveFinalPlayerOfMatch(matchId: Long, playerId: Long, playerName: String, rating: Int, votes: Int, onDone: () -> Unit, onError: (String) -> Unit) {
        val uid = auth.currentUser?.uid
        if (uid.isNullOrBlank()) { onError("Sign-in is not ready."); return }
        if (matchId <= 0L || playerId <= 0L) { onError("Invalid match or player."); return }
        db.collection("potmAwards").document(matchId.toString()).set(mapOf(
            "matchId" to matchId, "playerId" to playerId, "playerName" to playerName,
            "rating" to rating.coerceIn(0, 100), "votes" to votes.coerceAtLeast(0),
            "awardedByUid" to uid, "awardedAt" to FieldValue.serverTimestamp()
        )).addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not save final POTM award.") }
    }

'''
if marker not in r: raise SystemExit("POTM repository insertion anchor missing")
if "fun loadPlayerOfMatchVoteSummary" not in r:
    r = r.replace(marker, methods + marker, 1)
repo.write_text(r, encoding="utf-8")
print("Final POTM selection, persistence, and public award display added.")
