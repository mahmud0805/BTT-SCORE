from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
repo = root / "app/src/main/java/com/bttscore/app/FirebaseRepository.kt"

s = main.read_text(encoding="utf-8")
if "Starting XI & Bench" in s:
    print("Lineup patch already applied; skipping.")
    raise SystemExit(0)

if "import androidx.compose.foundation.rememberScrollState" not in s:
    s = s.replace(
        "import androidx.compose.foundation.Image\n",
        "import androidx.compose.foundation.Image\nimport androidx.compose.foundation.rememberScrollState\nimport androidx.compose.foundation.verticalScroll\n",
        1
    )

old = """    val homeAway: String,
    val status: String
)"""
new = """    val homeAway: String,
    val status: String,
    val startingXI: List<Long> = emptyList(),
    val substitutes: List<Long> = emptyList()
)"""
assert s.count(old) == 1
s = s.replace(old, new, 1)

s = s.replace(
    """                o.getString("venue"), o.getString("homeAway"), o.getString("status")
            )""",
    """                o.getString("venue"), o.getString("homeAway"), o.getString("status"),
                (o.optJSONArray("startingXI") ?: JSONArray()).let { a -> (0 until a.length()).map { a.getLong(it) } },
                (o.optJSONArray("substitutes") ?: JSONArray()).let { a -> (0 until a.length()).map { a.getLong(it) } }
            )""",
    1
)
s = s.replace(
    """            .put("homeAway", m.homeAway).put("status", m.status))""",
    """            .put("homeAway", m.homeAway).put("status", m.status)
            .put("startingXI", JSONArray(m.startingXI)).put("substitutes", JSONArray(m.substitutes)))""",
    1
)
s = s.replace(
    """    var showEventEditor by remember { mutableStateOf(false) }
""",
    """    var showEventEditor by remember { mutableStateOf(false) }
    var lineupMatch by remember { mutableStateOf<MatchRecord?>(null) }
""",
    1
)
s = s.replace(
    """                                TextButton(onClick = { editingMatch = match }) { Text("EDIT") }
""",
    """                                Column(horizontalAlignment = Alignment.End) {
                                    TextButton(onClick = { lineupMatch = match }) { Text("LINEUP") }
                                    TextButton(onClick = { editingMatch = match }) { Text("EDIT") }
                                }
""",
    1
)
anchor = """    if (showEventEditor && eventMatch != null && isAdmin) {
"""
insert = """    lineupMatch?.let { selected ->
        MatchLineupEditor(
            match = selected,
            players = players,
            onDismiss = { lineupMatch = null },
            onSave = { starters, bench ->
                val updated = matches.map { if (it.id == selected.id) it.copy(startingXI = starters, substitutes = bench) else it }
                busy = true
                firebase.replaceMatches(updated,
                    onDone = { onMatchesSaved(updated); busy = false; message = "Starting XI and substitutes saved."; lineupMatch = null },
                    onError = { busy = false; message = it })
            }
        )
    }

"""
assert s.count(anchor) == 1
s = s.replace(anchor, insert + anchor, 1)

anchor2 = """@Composable
private fun AdminPlayerEditor(
"""
composable = """@Composable
private fun MatchLineupEditor(
    match: MatchRecord,
    players: List<Player>,
    onDismiss: () -> Unit,
    onSave: (List<Long>, List<Long>) -> Unit
) {
    var starters by remember(match.id) { mutableStateOf(match.startingXI.toSet()) }
    var bench by remember(match.id) { mutableStateOf(match.substitutes.toSet()) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Starting XI & Bench • " + match.opponent) },
        text = {
            Column(Modifier.heightIn(max = 560.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("STARTING XI  •  \${starters.size}/11", fontWeight = FontWeight.Bold, color = Color(0xFF168BFF))
                players.forEach { player ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = player.id in starters, onCheckedChange = { checked ->
                            starters = if (checked && starters.size < 11) starters + player.id else starters - player.id
                            if (checked) bench = bench - player.id
                        }, enabled = player.id !in bench)
                        Text("#\${player.number}  \${player.name}  •  \${player.position}", fontSize = 12.sp)
                    }
                }
                Divider()
                Text("SUBSTITUTE BENCH  •  \${bench.size}", fontWeight = FontWeight.Bold, color = Color(0xFF168BFF))
                players.filter { it.id !in starters }.forEach { player ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = player.id in bench, onCheckedChange = { checked ->
                            bench = if (checked) bench + player.id else bench - player.id
                        })
                        Text("#\${player.number}  \${player.name}", fontSize = 12.sp)
                    }
                }
                Text("A player can be in the Starting XI or substitute bench, not both. Maximum 11 starters.", color = Color.Gray, fontSize = 10.sp)
            }
        },
        confirmButton = {
            TextButton(enabled = starters.isNotEmpty(), onClick = { onSave(starters.toList().sorted(), bench.toList().sorted()) }) { Text("SAVE LINEUP") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("CANCEL") } }
    )
}


"""
assert s.count(anchor2) == 1
s = s.replace(anchor2, composable + anchor2, 1)
main.write_text(s, encoding="utf-8")

r = repo.read_text(encoding="utf-8")
old_repo = """                MatchRecord(id, opponent, doc.getString("date") ?: "", doc.getString("venue") ?: "",
                    doc.getString("homeAway") ?: "Home", doc.getString("status") ?: "Scheduled")"""
new_repo = """                MatchRecord(id, opponent, doc.getString("date") ?: "", doc.getString("venue") ?: "",
                    doc.getString("homeAway") ?: "Home", doc.getString("status") ?: "Scheduled",
                    (doc.get("startingXI") as? List<*>)?.mapNotNull { (it as? Number)?.toLong() } ?: emptyList(),
                    (doc.get("substitutes") as? List<*>)?.mapNotNull { (it as? Number)?.toLong() } ?: emptyList())"""
assert r.count(old_repo) == 1
r = r.replace(old_repo, new_repo, 1)
old_map = """                "venue" to m.venue, "homeAway" to m.homeAway, "status" to m.status
"""
new_map = """                "venue" to m.venue, "homeAway" to m.homeAway, "status" to m.status,
                "startingXI" to m.startingXI, "substitutes" to m.substitutes
"""
assert r.count(old_map) == 1
r = r.replace(old_map, new_map, 1)
repo.write_text(r, encoding="utf-8")
print("Starting XI / substitute bench patch applied.")
