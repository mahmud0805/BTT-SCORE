from pathlib import Path
import sys, re
p = Path(sys.argv[1]) / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = p.read_text()
# Normal-user mode is intentionally read-only. Admin tools will be introduced
# behind Firebase-authenticated admin access, not exposed to anonymous users.
s = s.replace('''                    events = matchEvents,
                    onSave = { updated -> matches = updated; saveMatches(context, updated) },''',
'''                    events = matchEvents,
                    readOnly = true,
                    onSave = { updated -> matches = updated; saveMatches(context, updated) },''', 1)
s = s.replace('''    events: List<MatchEvent>,
    onSave: (List<MatchRecord>) -> Unit,''',
'''    events: List<MatchEvent>,
    readOnly: Boolean,
    onSave: (List<MatchRecord>) -> Unit,''', 1)
s = s.replace('''            onStatusChange = { status ->
                val updated = matches.map { if (it.id == selectedMatch!!.id) it.copy(status = status) else it }
                onSave(updated)
                selectedMatch = updated.firstOrNull { it.id == selectedMatch!!.id }
            },
            modifier = modifier''',
'''            onStatusChange = { status ->
                if (!readOnly) {
                    val updated = matches.map { if (it.id == selectedMatch!!.id) it.copy(status = status) else it }
                    onSave(updated)
                    selectedMatch = updated.firstOrNull { it.id == selectedMatch!!.id }
                }
            },
            readOnly = readOnly,
            modifier = modifier''', 1)
s = s.replace('''            Button(onClick = { showAdd = true }) { Text("+ Add Match") }''',
'''            if (!readOnly) Button(onClick = { showAdd = true }) { Text("+ Add Match") }''', 1)
s = s.replace('''                                TextButton(onClick = { editing = match }) { Text("Edit") }''',
'''                                if (!readOnly) TextButton(onClick = { editing = match }) { Text("Edit") }''', 1)
s = s.replace('''    onStatusChange: (String) -> Unit,
    modifier: Modifier = Modifier
) {''',
'''    onStatusChange: (String) -> Unit,
    readOnly: Boolean,
    modifier: Modifier = Modifier
) {''', 1)
s = s.replace('''        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
            Button(onClick = { onStatusChange("Live") }, modifier = Modifier.weight(1f)) { Text("Start Live") }
            OutlinedButton(onClick = { onStatusChange("Completed") }, modifier = Modifier.weight(1f)) { Text("Finish") }
        }
        Button(onClick = { showEventDialog = true }, modifier = Modifier.fillMaxWidth()) {
            Text("+ Add Match Event")
        }''',
'''        if (!readOnly) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                Button(onClick = { onStatusChange("Live") }, modifier = Modifier.weight(1f)) { Text("Start Live") }
                OutlinedButton(onClick = { onStatusChange("Completed") }, modifier = Modifier.weight(1f)) { Text("Finish") }
            }
            Button(onClick = { showEventDialog = true }, modifier = Modifier.fillMaxWidth()) {
                Text("+ Add Match Event")
            }
        } else {
            Text("VIEW ONLY • Match updates are managed by BTT Admin.", color = Color.LightGray, fontSize = 11.sp)
        }''', 1)
# Guard the event dialog even if future UI state changes.
s = s.replace('''    if (showEventDialog) {''','''    if (showEventDialog && !readOnly) {''', 1)
p.write_text(s)


# Keep the public Squad screen read-only as well.
s = re.sub(
    r'("Squad"\s*->\s*SquadScreen\(\s*players\s*=\s*players,)',
    r'\1\n                    readOnly = true,',
    s,
    count=1
)
start = s.find("private fun SquadScreen(")
end = s.find("@Composable\nprivate fun PlayerEditor(", start)
if start < 0 or end < 0:
    raise SystemExit("Cannot locate SquadScreen boundaries")
block = s[start:end]
block = block.replace(
    "private fun SquadScreen(players: List<Player>, onSave: (List<Player>) -> Unit, modifier: Modifier = Modifier) {",
    "private fun SquadScreen(players: List<Player>, readOnly: Boolean, onSave: (List<Player>) -> Unit, modifier: Modifier = Modifier) {",
    1
)
block = block.replace(
    'Button(onClick = { showAdd = true }) { Text("+ Add Player") }',
    'if (!readOnly) Button(onClick = { showAdd = true }) { Text("+ Add Player") }',
    1
)
block = block.replace(
    'TextButton(onClick = { editing = player }) { Text("Edit") }',
    'if (!readOnly) TextButton(onClick = { editing = player }) { Text("Edit") }',
    1
)
block = block.replace("if (showAdd) PlayerEditor(", "if (showAdd && !readOnly) PlayerEditor(", 1)
block = block.replace("    editing?.let { selected ->", "    if (!readOnly) editing?.let { selected ->", 1)
block = block.replace(
    '        Spacer(Modifier.height(12.dp))\n        OutlinedTextField(',
    '        if (readOnly) Text("VIEW ONLY • Squad updates are managed by BTT Admin.", color = Color.LightGray, fontSize = 11.sp)\n        Spacer(Modifier.height(12.dp))\n        OutlinedTextField(',
    1
)
s = s[:start] + block + s[end:]
p.write_text(s)
