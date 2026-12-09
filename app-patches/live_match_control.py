from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
repo = root / "app/src/main/java/com/bttscore/app/FirebaseRepository.kt"
s = main.read_text(encoding="utf-8")
if "MATCH CLOCK & SUBSTITUTIONS" in s:
    raise SystemExit("Live match control already applied.")
s = s.replace("import org.json.JSONObject\n", "import org.json.JSONObject\nimport kotlinx.coroutines.delay\n", 1)

old = """    val startingXI: List<Long> = emptyList(),
    val substitutes: List<Long> = emptyList()
)"""
new = """    val startingXI: List<Long> = emptyList(),
    val substitutes: List<Long> = emptyList(),
    val clockStartedAtMillis: Long = 0L,
    val elapsedSeconds: Long = 0L,
    val clockState: String = "STOPPED",
    val period: String = "1st Half",
    val substitutionLog: List<String> = emptyList()
)"""
assert s.count(old) == 1
s = s.replace(old, new, 1)

old = """                (o.optJSONArray("substitutes") ?: JSONArray()).let { a -> (0 until a.length()).map { a.getLong(it) } }
            )"""
new = """                (o.optJSONArray("substitutes") ?: JSONArray()).let { a -> (0 until a.length()).map { a.getLong(it) } },
                o.optLong("clockStartedAtMillis", 0L), o.optLong("elapsedSeconds", 0L),
                o.optString("clockState", "STOPPED"), o.optString("period", "1st Half"),
                (o.optJSONArray("substitutionLog") ?: JSONArray()).let { a -> (0 until a.length()).map { a.getString(it) } }
            )"""
assert s.count(old) == 1
s = s.replace(old, new, 1)

old = """            .put("startingXI", JSONArray(m.startingXI)).put("substitutes", JSONArray(m.substitutes)))"""
new = """            .put("startingXI", JSONArray(m.startingXI)).put("substitutes", JSONArray(m.substitutes))
            .put("clockStartedAtMillis", m.clockStartedAtMillis).put("elapsedSeconds", m.elapsedSeconds)
            .put("clockState", m.clockState).put("period", m.period)
            .put("substitutionLog", JSONArray(m.substitutionLog)))"""
assert s.count(old) == 1
s = s.replace(old, new, 1)

old = """                Column(Modifier.heightIn(max = 420.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {"""
new = """                Column(Modifier.heightIn(max = 560.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                    MatchControlPanel(match = selected, players = players, busy = busy,
                        onSave = { changed, success ->
                            val updated = matches.map { if (it.id == changed.id) changed else it }
                            busy = true
                            firebase.replaceMatches(updated,
                                onDone = { onMatchesSaved(updated); busy = false; message = success; eventMatch = changed },
                                onError = { busy = false; message = it })
                        })"""
assert s.count(old) == 1
s = s.replace(old, new, 1)

anchor = """@Composable
private fun MatchLineupEditor("""
panel = """@Composable
private fun MatchControlPanel(
    match: MatchRecord, players: List<Player>, busy: Boolean,
    onSave: (MatchRecord, String) -> Unit
) {
    var now by remember(match.id, match.clockStartedAtMillis) { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(match.id, match.clockState, match.clockStartedAtMillis) {
        while (match.clockState == "RUNNING") { now = System.currentTimeMillis(); delay(1000) }
    }
    val elapsed = match.elapsedSeconds + if (match.clockState == "RUNNING" && match.clockStartedAtMillis > 0L)
        ((now - match.clockStartedAtMillis).coerceAtLeast(0L) / 1000L) else 0L
    var outId by remember(match.id) { mutableStateOf(match.startingXI.firstOrNull() ?: 0L) }
    var inId by remember(match.id) { mutableStateOf(match.substitutes.firstOrNull() ?: 0L) }
    var minute by remember(match.id) { mutableStateOf((elapsed / 60L).toString()) }
    var outMenu by remember { mutableStateOf(false) }
    var inMenu by remember { mutableStateOf(false) }
    val starters = players.filter { it.id in match.startingXI }
    val bench = players.filter { it.id in match.substitutes }
    Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF102235))) {
        Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
            Text("MATCH CLOCK & SUBSTITUTIONS", color = ElectricBlue, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Text(match.period + " • " + String.format("%02d:%02d", elapsed / 60, elapsed % 60),
                fontSize = 25.sp, fontWeight = FontWeight.Black)
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                Button(enabled = !busy && match.clockState != "RUNNING" && match.status != "Completed",
                    onClick = { onSave(match.copy(status = "Live", clockState = "RUNNING", clockStartedAtMillis = System.currentTimeMillis()), "Match clock started.") },
                    modifier = Modifier.weight(1f)) { Text("START / RESUME", fontSize = 10.sp) }
                OutlinedButton(enabled = !busy && match.clockState == "RUNNING",
                    onClick = { onSave(match.copy(elapsedSeconds = elapsed, clockStartedAtMillis = 0L, clockState = "PAUSED"), "Match clock paused.") },
                    modifier = Modifier.weight(1f)) { Text("PAUSE", fontSize = 10.sp) }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                OutlinedButton(enabled = !busy && match.status != "Completed",
                    onClick = { onSave(match.copy(period = "Half-time", elapsedSeconds = elapsed, clockStartedAtMillis = 0L, clockState = "PAUSED", status = "Half-time"), "Half-time saved.") },
                    modifier = Modifier.weight(1f)) { Text("HALF-TIME", fontSize = 9.sp) }
                OutlinedButton(enabled = !busy && match.status != "Completed",
                    onClick = { onSave(match.copy(period = "2nd Half", elapsedSeconds = maxOf(elapsed, 2700L), clockStartedAtMillis = 0L, clockState = "PAUSED", status = "Live"), "Second half ready.") },
                    modifier = Modifier.weight(1f)) { Text("2ND HALF", fontSize = 9.sp) }
                OutlinedButton(enabled = !busy && match.status != "Completed",
                    onClick = { onSave(match.copy(status = "Completed", clockState = "STOPPED", elapsedSeconds = elapsed, clockStartedAtMillis = 0L), "Match marked completed.") },
                    modifier = Modifier.weight(1f)) { Text("FINISH", fontSize = 9.sp) }
            }
            Divider(color = Color(0xFF36506A))
            Text("SUBSTITUTION", fontWeight = FontWeight.Bold, fontSize = 12.sp)
            Box {
                OutlinedButton(onClick = { outMenu = true }, enabled = starters.isNotEmpty(), modifier = Modifier.fillMaxWidth()) {
                    Text("OUT: " + (players.firstOrNull { it.id == outId }?.name ?: "Select player"))
                }
                DropdownMenu(expanded = outMenu, onDismissRequest = { outMenu = false }) {
                    starters.forEach { p -> DropdownMenuItem(text = { Text("#" + p.number + " " + p.name) }, onClick = { outId = p.id; outMenu = false }) }
                }
            }
            Box {
                OutlinedButton(onClick = { inMenu = true }, enabled = bench.isNotEmpty(), modifier = Modifier.fillMaxWidth()) {
                    Text("IN: " + (players.firstOrNull { it.id == inId }?.name ?: "Select substitute"))
                }
                DropdownMenu(expanded = inMenu, onDismissRequest = { inMenu = false }) {
                    bench.forEach { p -> DropdownMenuItem(text = { Text("#" + p.number + " " + p.name) }, onClick = { inId = p.id; inMenu = false }) }
                }
            }
            OutlinedTextField(value = minute, onValueChange = { minute = it.filter(Char::isDigit).take(3) },
                label = { Text("Substitution minute") }, singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.fillMaxWidth())
            Button(enabled = !busy && outId != 0L && inId != 0L && outId != inId &&
                outId in match.startingXI && inId in match.substitutes && minute.isNotBlank(),
                onClick = {
                    val changed = match.copy(
                        startingXI = match.startingXI - outId + inId,
                        substitutes = match.substitutes - inId + outId,
                        substitutionLog = match.substitutionLog + (minute.trim() + "|" + outId + "|" + inId)
                    )
                    onSave(changed, "Substitution saved to match history.")
                }, modifier = Modifier.fillMaxWidth()) { Text("SAVE SUBSTITUTION") }
            match.substitutionLog.forEach { entry ->
                val p = entry.split("|")
                if (p.size == 3) {
                    val outName = players.firstOrNull { it.id == p[1].toLongOrNull() }?.name ?: "Player"
                    val inName = players.firstOrNull { it.id == p[2].toLongOrNull() }?.name ?: "Player"
                    Text(p[0] + "'  " + outName + " → " + inName, color = Color.LightGray, fontSize = 11.sp)
                }
            }
        }
    }
}


"""
assert s.count(anchor) == 1
s = s.replace(anchor, panel + anchor, 1)
main.write_text(s, encoding="utf-8")

r = repo.read_text(encoding="utf-8")
old = """                    (doc.get("substitutes") as? List<*>)?.mapNotNull { (it as? Number)?.toLong() } ?: emptyList())"""
new = """                    (doc.get("substitutes") as? List<*>)?.mapNotNull { (it as? Number)?.toLong() } ?: emptyList(),
                    doc.getLong("clockStartedAtMillis") ?: 0L, doc.getLong("elapsedSeconds") ?: 0L,
                    doc.getString("clockState") ?: "STOPPED", doc.getString("period") ?: "1st Half",
                    (doc.get("substitutionLog") as? List<*>)?.mapNotNull { it as? String } ?: emptyList())"""
assert r.count(old) == 1
r = r.replace(old, new, 1)
old = """                "startingXI" to m.startingXI, "substitutes" to m.substitutes
"""
new = """                "startingXI" to m.startingXI, "substitutes" to m.substitutes,
                "clockStartedAtMillis" to m.clockStartedAtMillis, "elapsedSeconds" to m.elapsedSeconds,
                "clockState" to m.clockState, "period" to m.period, "substitutionLog" to m.substitutionLog
"""
assert r.count(old) == 1
r = r.replace(old, new, 1)
repo.write_text(r, encoding="utf-8")
print("Live match clock and substitution controls applied.")
