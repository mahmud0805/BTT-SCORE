from pathlib import Path
import sys
root = Path(sys.argv[1])
base = root / "app/src/main/java/com/bttscore/app"
repo = base / "FirebaseRepository.kt"
profiles = base / "PlayerProfilesScreen.kt"
main = base / "MainActivity.kt"

r = repo.read_text(encoding="utf-8")
if "fun listenRewardAdjustments(" not in r:
    marker = "    fun listenMyPlayerReward("
    method = """    fun listenRewardAdjustments(
        adminView: Boolean,
        uid: String,
        onData: (List<RewardAdjustment>) -> Unit,
        onError: (String) -> Unit
    ): ListenerRegistration {
        val base = db.collection("matchRewardAdjustments")
        val query = if (adminView) base.orderBy("createdAt", com.google.firebase.firestore.Query.Direction.DESCENDING)
            else base.whereEqualTo("userUid", uid)
        return query.addSnapshotListener { snapshot, error ->
            if (error != null) { onError(error.localizedMessage ?: "Reward adjustment history sync failed."); return@addSnapshotListener }
            val rows = snapshot?.documents.orEmpty().map { doc ->
                RewardAdjustment(
                    id = doc.id,
                    matchId = doc.getLong("matchId") ?: 0L,
                    playerId = doc.getLong("playerId") ?: 0L,
                    userUid = doc.getString("userUid").orEmpty(),
                    xpDelta = (doc.getLong("xpDelta") ?: 0L).toInt(),
                    coinsDelta = (doc.getLong("coinsDelta") ?: 0L).toInt(),
                    pendingXp = (doc.getLong("pendingXp") ?: 0L).toInt(),
                    pendingCoins = (doc.getLong("pendingCoins") ?: 0L).toInt(),
                    oldRating = (doc.getLong("oldRating") ?: 0L).toInt(),
                    newRating = (doc.getLong("newRating") ?: 0L).toInt(),
                    adjustedByUid = doc.getString("adjustedByUid").orEmpty(),
                    createdAtMillis = doc.getTimestamp("createdAt")?.toDate()?.time ?: 0L
                )
            }
            onData(rows.sortedByDescending { it.createdAtMillis })
        }
    }

"""
    if marker not in r: raise SystemExit("Firebase repository listener insertion point missing")
    r = r.replace(marker, method + marker, 1)
repo.write_text(r, encoding="utf-8")

p = profiles.read_text(encoding="utf-8")
if "data class RewardAdjustment(" not in p:
    marker = "data class PlayerReward("
    model = """data class RewardAdjustment(
    val id: String,
    val matchId: Long,
    val playerId: Long,
    val userUid: String,
    val xpDelta: Int,
    val coinsDelta: Int,
    val pendingXp: Int,
    val pendingCoins: Int,
    val oldRating: Int,
    val newRating: Int,
    val adjustedByUid: String,
    val createdAtMillis: Long
)

"""
    if marker not in p: raise SystemExit("Player reward model insertion point missing")
    p = p.replace(marker, model + marker, 1)
# Player's own history listener within profile screen.
if "var ownRewardAdjustments by remember" not in p:
    marker = "    var selectedId by remember { mutableStateOf<Long?>(null) }"
    p = p.replace(marker, marker + """
    var ownRewardAdjustments by remember { mutableStateOf<List<RewardAdjustment>>(emptyList()) }
    var adjustmentHistoryError by remember { mutableStateOf("") }
    DisposableEffect(currentUid) {
        var listener: com.google.firebase.firestore.ListenerRegistration? = null
        if (currentUid.isNotBlank()) listener = firebase.listenRewardAdjustments(
            adminView = false, uid = currentUid,
            onData = { ownRewardAdjustments = it; adjustmentHistoryError = "" },
            onError = { adjustmentHistoryError = it }
        )
        onDispose { listener?.remove() }
    }
""", 1)
# Add personal adjustment list under reward card, before career match-by-match.
marker = '                        Text("Match-by-match record", color = blue, style = MaterialTheme.typography.titleSmall)'
block = """                        Text("REWARD ADJUSTMENT HISTORY", color = blue, style = MaterialTheme.typography.titleSmall)
                        val playerAdjustments = ownRewardAdjustments.filter { it.playerId == player.id && it.userUid == currentUid }
                        if (adjustmentHistoryError.isNotBlank()) Text(adjustmentHistoryError, color = Color(0xFFFFC857), style = MaterialTheme.typography.bodySmall)
                        if (playerAdjustments.isEmpty()) Text("No reward corrections recorded.", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                        playerAdjustments.take(15).forEach { item ->
                            val match = matches.firstOrNull { it.id == item.matchId }
                            Column(Modifier.fillMaxWidth().background(Color(0xFF202D3E), RoundedCornerShape(10.dp)).padding(10.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                Text("vs ${match?.opponent ?: "Match #${item.matchId}"}", color = white, style = MaterialTheme.typography.labelLarge)
                                Text("XP ${if (item.xpDelta >= 0) "+" else ""}${item.xpDelta}  •  Coins ${if (item.coinsDelta >= 0) "+" else ""}${item.coinsDelta}", color = Color(0xFF70C8FF), style = MaterialTheme.typography.bodyMedium)
                                if (item.pendingXp != 0 || item.pendingCoins != 0) Text("Pending: XP ${item.pendingXp} • Coins ${item.pendingCoins}", color = Color(0xFFFFC857), style = MaterialTheme.typography.bodySmall)
                                Text("Rating: ${formatPlayerRating(item.oldRating)} → ${formatPlayerRating(item.newRating)}", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                            }
                        }
"""
if "REWARD ADJUSTMENT HISTORY" not in p:
    if marker not in p: raise SystemExit("Player history UI insertion point missing")
    p = p.replace(marker, block + marker, 1)
profiles.write_text(p, encoding="utf-8")

m = main.read_text(encoding="utf-8")
# Admin-only history state + listener.
if "var adminRewardAdjustments by remember" not in m:
    marker = '    var reports by remember { mutableStateOf<List<Map<String, Any>>>(emptyList()) }'
    state = marker + """
    var adminRewardAdjustments by remember { mutableStateOf<List<RewardAdjustment>>(emptyList()) }
    var adjustmentAdminError by remember { mutableStateOf("") }"""
    if marker not in m: raise SystemExit("Admin history state insertion point missing")
    m = m.replace(marker, state, 1)
    marker = "    DisposableEffect(isAdmin) {"
    listener = """    DisposableEffect(isAdmin) {
        var adjustmentListener: com.google.firebase.firestore.ListenerRegistration? = null
        if (isAdmin) adjustmentListener = firebase.listenRewardAdjustments(
            adminView = true, uid = firebase.currentUserId(),
            onData = { adminRewardAdjustments = it; adjustmentAdminError = "" },
            onError = { adjustmentAdminError = it }
        )
        onDispose { adjustmentListener?.remove() }
    }

"""
    if marker not in m: raise SystemExit("Admin listener insertion point missing")
    m = m.replace(marker, listener + marker, 1)
# Add history cards at bottom of Rewards branch after completed match list.
needle = """                LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(completed, key = { it.id }) { match ->"""
# locate Rewards branch, and its close before else report inbox.
branch_start = m.index('            } else if (section == "Rewards") {')
branch_end = m.index('            } else {\n                Text("PLAYER REPORT INBOX', branch_start)
branch = m[branch_start:branch_end]
if "ADJUSTMENT AUDIT HISTORY" not in branch:
    close = "                }\n"
    pos = branch.rfind(close)
    if pos < 0: raise SystemExit("Rewards branch closing point missing")
    history = """                Text("ADJUSTMENT AUDIT HISTORY • ${adminRewardAdjustments.size}", color = Color(0xFF70C8FF), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                if (adjustmentAdminError.isNotBlank()) Text(adjustmentAdminError, color = Color(0xFFFFC857), fontSize = 11.sp)
                if (adminRewardAdjustments.isEmpty()) Text("No reward adjustments have been recorded.", color = Color(0xFF9FB4C9), fontSize = 11.sp)
                adminRewardAdjustments.take(30).forEach { item ->
                    val player = players.firstOrNull { it.id == item.playerId }
                    val match = matches.firstOrNull { it.id == item.matchId }
                    Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)), shape = RoundedCornerShape(12.dp)) {
                        Column(Modifier.fillMaxWidth().padding(10.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                            Text("${player?.name ?: "Player #${item.playerId}"} • vs ${match?.opponent ?: "Match #${item.matchId}"}", color = SoftWhite, fontWeight = FontWeight.Bold, fontSize = 12.sp)
                            Text("XP ${if (item.xpDelta >= 0) "+" else ""}${item.xpDelta} • Coins ${if (item.coinsDelta >= 0) "+" else ""}${item.coinsDelta}", color = Color(0xFF70C8FF), fontSize = 11.sp)
                            Text("Pending XP ${item.pendingXp} • Pending Coins ${item.pendingCoins} • Rating ${item.oldRating} → ${item.newRating}", color = Color(0xFFFFC857), fontSize = 10.sp)
                            Text("Admin UID: ${item.adjustedByUid}", color = Color(0xFF8299B0), fontSize = 9.sp)
                        }
                    }
                }
"""
    branch = branch[:pos] + close + history + branch[pos+len(close):]
    m = m[:branch_start] + branch + m[branch_end:]
main.write_text(m, encoding="utf-8")
print("Reward adjustment history listeners and Admin/Player UI added.")
