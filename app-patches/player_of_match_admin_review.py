from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
repo = root / "app/src/main/java/com/bttscore/app/FirebaseRepository.kt"

s = main.read_text(encoding="utf-8")
anchor = '''        Text("LIVE PLAYER RATINGS", fontWeight = FontWeight.Bold, color = ElectricBlue)
'''
ui = '''        if (match.status.equals("Completed", true) && !readOnly) {
            var voteTotals by remember(match.id) { mutableStateOf<Map<Long, Int>>(emptyMap()) }
            var voteSummaryLoaded by remember(match.id) { mutableStateOf(false) }
            var voteSummaryError by remember(match.id) { mutableStateOf("") }
            LaunchedEffect(match.id) {
                firebase.loadPlayerOfMatchVoteSummary(match.id,
                    onResult = { voteTotals = it; voteSummaryLoaded = true },
                    onError = { voteSummaryError = it; voteSummaryLoaded = true })
            }
            val eligibleIds = (match.startingXI + match.substitutes).distinct()
            val potmCandidates = if (eligibleIds.isNotEmpty()) players.filter { it.id in eligibleIds }
                else players.filter { p -> events.any { it.playerName.equals(p.name, true) } }
            val opponentGoalsForPotm = events.count { it.eventType.equals("Opponent Goal", true) || it.eventType.equals("Own Goal", true) }
            val potmRows = potmCandidates.map { player ->
                val rating = calculateAutomaticPlayerRating(player, events.filter { it.playerName.equals(player.name, true) }, opponentGoalsForPotm)
                Triple(player, rating, voteTotals[player.id] ?: 0)
            }.sortedWith(compareByDescending<Triple<Player, Double, Int>> { it.third }.thenByDescending { it.second })
            Card(colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(16.dp)) {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                    Text("POTM ADMIN REVIEW", color = ElectricBlue, fontWeight = FontWeight.Bold)
                    Text("Review combines automatic performance rating and community votes. Final award remains an admin decision.", color = Color.LightGray, fontSize = 11.sp)
                    if (!voteSummaryLoaded) Text("Loading vote totals…", color = Color.LightGray, fontSize = 12.sp)
                    else if (voteSummaryError.isNotBlank()) Text(voteSummaryError, color = Color(0xFFFF8A80), fontSize = 11.sp)
                    else if (potmRows.isEmpty()) Text("No eligible players.", color = Color.LightGray, fontSize = 12.sp)
                    else potmRows.forEachIndexed { index, row ->
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                            Text("\${index + 1}. #\${row.first.number} \${row.first.name}", Modifier.weight(1f), fontSize = 12.sp)
                            Text("\${formatPlayerRating(row.second)} • \${row.third} votes", color = ElectricBlue, fontWeight = FontWeight.Bold, fontSize = 11.sp)
                        }
                    }
                }
            }
        }
'''
if anchor not in s: raise SystemExit("POTM admin review insertion anchor missing")
s = s.replace(anchor, ui + anchor, 1)
main.write_text(s, encoding="utf-8")

r = repo.read_text(encoding="utf-8")
marker = '''    fun listenMatchEvents(onData: (List<MatchEvent>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
'''
method = '''    fun loadPlayerOfMatchVoteSummary(matchId: Long, onResult: (Map<Long, Int>) -> Unit, onError: (String) -> Unit) {
        if (auth.currentUser == null) { onError("Sign-in is not ready."); return }
        db.collection("votes").whereEqualTo("matchId", matchId.toString()).get()
            .addOnSuccessListener { snapshot ->
                val totals = snapshot.documents.mapNotNull { it.getString("playerId")?.toLongOrNull() }
                    .groupingBy { it }.eachCount()
                onResult(totals)
            }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not load POTM vote totals.") }
    }

'''
if marker not in r: raise SystemExit("POTM vote summary repository insertion anchor missing")
r = r.replace(marker, method + marker, 1)
repo.write_text(r, encoding="utf-8")
print("Added admin-only POTM vote tally and rating review panel.")
