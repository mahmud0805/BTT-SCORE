from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
repo = root / "app/src/main/java/com/bttscore/app/FirebaseRepository.kt"
s = main.read_text(encoding="utf-8")

old = '''                    readOnly = true,
                    onSave = { updated -> matches = updated; saveMatches(context, updated) },'''
new = '''                    readOnly = true,
                    firebase = firebase,
                    currentUid = currentUid,
                    onSave = { updated -> matches = updated; saveMatches(context, updated) },'''
if old not in s: raise SystemExit("MatchManagementScreen call anchor missing")
s = s.replace(old, new, 1)

old = '''    readOnly: Boolean,
    onSave: (List<MatchRecord>) -> Unit,'''
new = '''    readOnly: Boolean,
    firebase: FirebaseRepository,
    currentUid: String,
    onSave: (List<MatchRecord>) -> Unit,'''
if old not in s: raise SystemExit("MatchManagementScreen signature anchor missing")
s = s.replace(old, new, 1)

old = '''            readOnly = readOnly,
            modifier = modifier
'''
new = '''            readOnly = readOnly,
            firebase = firebase,
            currentUid = currentUid,
            modifier = modifier
'''
if old not in s: raise SystemExit("MatchLiveScreen invocation anchor missing")
s = s.replace(old, new, 1)

old = '''    readOnly: Boolean,
    modifier: Modifier = Modifier
) {
    var showEventDialog'''
new = '''    readOnly: Boolean,
    firebase: FirebaseRepository,
    currentUid: String,
    modifier: Modifier = Modifier
) {
    var showEventDialog'''
if old not in s: raise SystemExit("MatchLiveScreen signature anchor missing")
s = s.replace(old, new, 1)

anchor = '''        Text("LIVE PLAYER RATINGS", fontWeight = FontWeight.Bold, color = ElectricBlue)
'''
vote_ui = '''        if (match.status.equals("Completed", true)) {
            var myVotePlayerId by remember(match.id, currentUid) { mutableStateOf<Long?>(null) }
            var voteLoaded by remember(match.id, currentUid) { mutableStateOf(false) }
            var voteMessage by remember(match.id) { mutableStateOf("") }
            LaunchedEffect(match.id, currentUid) {
                if (currentUid.isNotBlank()) {
                    firebase.loadMyPlayerOfMatchVote(match.id,
                        onResult = { myVotePlayerId = it; voteLoaded = true },
                        onError = { voteMessage = it; voteLoaded = true })
                }
            }
            val eligibleIds = (match.startingXI + match.substitutes).distinct()
            val voteCandidates = if (eligibleIds.isNotEmpty()) {
                players.filter { it.id in eligibleIds }
            } else {
                players.filter { player -> events.any { it.playerName.equals(player.name, true) } }
            }
            Card(colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(16.dp)) {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("PLAYER OF THE MATCH VOTE", color = ElectricBlue, fontWeight = FontWeight.Bold)
                    Text("Choose the player you think performed best. Each account gets one vote per match.", color = Color.LightGray, fontSize = 11.sp)
                    if (!voteLoaded) {
                        Text("Loading your vote…", color = Color.LightGray, fontSize = 12.sp)
                    } else if (myVotePlayerId != null) {
                        val chosen = voteCandidates.firstOrNull { it.id == myVotePlayerId }
                        Text("Your vote: " + (chosen?.name ?: "Player #$myVotePlayerId"), color = Color(0xFF75D69C), fontWeight = FontWeight.Bold)
                    } else if (voteCandidates.isEmpty()) {
                        Text("No eligible players found for this match.", color = Color.LightGray, fontSize = 12.sp)
                    } else {
                        voteCandidates.forEach { candidate ->
                            OutlinedButton(
                                enabled = voteLoaded && myVotePlayerId == null && voteMessage.isBlank(),
                                onClick = {
                                    firebase.castPlayerOfMatchVote(match.id, candidate.id,
                                        onDone = { myVotePlayerId = candidate.id; voteMessage = "Vote submitted successfully." },
                                        onError = { voteMessage = it })
                                },
                                modifier = Modifier.fillMaxWidth()
                            ) { Text("#\${candidate.number}  \${candidate.name}  •  \${candidate.position}") }
                        }
                    }
                    if (voteMessage.isNotBlank()) Text(voteMessage, color = ElectricBlue, fontSize = 11.sp)
                }
            }
        }
'''
if anchor not in s: raise SystemExit("POTM vote UI insertion anchor missing")
s = s.replace(anchor, vote_ui + anchor, 1)
main.write_text(s, encoding="utf-8")

r = repo.read_text(encoding="utf-8")
marker = '''    fun listenMatchEvents(onData: (List<MatchEvent>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
'''
methods = '''    fun loadMyPlayerOfMatchVote(matchId: Long, onResult: (Long?) -> Unit, onError: (String) -> Unit) {
        val uid = auth.currentUser?.uid
        if (uid.isNullOrBlank()) { onError("Sign-in is not ready. Please try again."); return }
        db.collection("votes").document("\${matchId}_$uid").get()
            .addOnSuccessListener { doc -> onResult(doc.getString("playerId")?.toLongOrNull()) }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not load your match vote.") }
    }

    fun castPlayerOfMatchVote(matchId: Long, playerId: Long, onDone: () -> Unit, onError: (String) -> Unit) {
        val uid = auth.currentUser?.uid
        if (uid.isNullOrBlank()) { onError("Sign-in is not ready. Please try again."); return }
        if (matchId <= 0L || playerId <= 0L) { onError("Invalid match or player."); return }
        val ref = db.collection("votes").document("\${matchId}_$uid")
        db.runTransaction { transaction ->
            val existing = transaction.get(ref)
            if (existing.exists()) throw IllegalStateException("You have already voted in this match.")
            transaction.set(ref, mapOf(
                "matchId" to matchId.toString(),
                "playerId" to playerId.toString(),
                "voterUid" to uid,
                "createdAt" to FieldValue.serverTimestamp()
            ))
            null
        }.addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Your vote could not be saved.") }
    }

'''
if marker not in r: raise SystemExit("FirebaseRepository POTM methods insertion point missing")
r = r.replace(marker, methods + marker, 1)
repo.write_text(r, encoding="utf-8")
print("One-account-one-vote Player of the Match voting added.")
