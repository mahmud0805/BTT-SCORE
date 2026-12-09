from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
source = main.read_text(encoding="utf-8")

old = '''    var eventMatch by remember { mutableStateOf<MatchRecord?>(null) }
    var showEventEditor by remember { mutableStateOf(false) }
    var lineupMatch by remember { mutableStateOf<MatchRecord?>(null) }'''
new = '''    var eventMatch by remember { mutableStateOf<MatchRecord?>(null) }
    var showEventEditor by remember { mutableStateOf(false) }
    var editingEvent by remember { mutableStateOf<MatchEvent?>(null) }
    var lineupMatch by remember { mutableStateOf<MatchRecord?>(null) }'''
if old in source:
    source = source.replace(old, new, 1)
elif "var editingEvent by remember" not in source:
    raise SystemExit("Admin event state insertion point missing")

old = '''                            Text("\${event.minute}'  \${event.eventType} • \${event.playerName}", Modifier.weight(1f), fontSize = 12.sp)
                            TextButton(onClick = {
                                val updated = events.filterNot { it.id == event.id }'''
new = '''                            Text("\${event.minute}'  \${event.eventType} • \${event.playerName}", Modifier.weight(1f), fontSize = 12.sp)
                            TextButton(onClick = {
                                editingEvent = event
                                showEventEditor = true
                            }, enabled = !busy) { Text("EDIT") }
                            TextButton(onClick = {
                                val updated = events.filterNot { it.id == event.id }'''
old = old.replace("\\\\$", "$ ").replace("$ ", "$")
new = new.replace("\\\\$", "$ ").replace("$ ", "$")
if old in source:
    source = source.replace(old, new, 1)
elif 'editingEvent = event' not in source:
    raise SystemExit("Admin event row edit insertion point missing")

old = '''    if (showEventEditor && eventMatch != null && isAdmin) {
        MatchEventEditor(players = players, onDismiss = { showEventEditor = false },
            onSave = { playerName, type, minute ->
                val updated = events + MatchEvent((events.maxOfOrNull { it.id } ?: 0L) + 1L, eventMatch!!.id, playerName, type, minute)
                busy = true
                firebase.replaceMatchEvents(updated,
                    onDone = { onEventsSaved(updated); busy = false; message = "Match event saved to cloud."; showEventEditor = false },
                    onError = { busy = false; message = it })
            })
    }'''
new = '''    if (showEventEditor && eventMatch != null && isAdmin) {
        MatchEventEditor(players = players, initial = editingEvent,
            onDismiss = { showEventEditor = false; editingEvent = null },
            onSave = { playerName, type, minute ->
                val current = editingEvent
                val updated = if (current == null) {
                    events + MatchEvent((events.maxOfOrNull { it.id } ?: 0L) + 1L, eventMatch!!.id, playerName, type, minute)
                } else {
                    events.map { if (it.id == current.id) current.copy(playerName = playerName, eventType = type, minute = minute) else it }
                }
                busy = true
                firebase.replaceMatchEvents(updated,
                    onDone = {
                        onEventsSaved(updated)
                        busy = false
                        message = if (current == null) "Match event saved to cloud." else "Match event updated."
                        showEventEditor = false
                        editingEvent = null
                    },
                    onError = { busy = false; message = it })
            })
    }'''
if old in source:
    source = source.replace(old, new, 1)
elif "current.copy(playerName = playerName" not in source:
    raise SystemExit("Admin event editor save block missing")

old = '''private fun MatchEventEditor(
    players: List<Player>,
    onDismiss: () -> Unit,
    onSave: (String, String, String) -> Unit
) {
    var playerName by remember { mutableStateOf(players.firstOrNull()?.name ?: "Team") }
    var eventType by remember { mutableStateOf(matchEventTypes.first()) }
    var minute by remember { mutableStateOf("") }'''
new = '''private fun MatchEventEditor(
    players: List<Player>,
    initial: MatchEvent? = null,
    onDismiss: () -> Unit,
    onSave: (String, String, String) -> Unit
) {
    var playerName by remember(initial) { mutableStateOf(initial?.playerName ?: players.firstOrNull()?.name ?: "Team") }
    var eventType by remember(initial) { mutableStateOf(initial?.eventType ?: matchEventTypes.first()) }
    var minute by remember(initial) { mutableStateOf(initial?.minute ?: "") }'''
if old in source:
    source = source.replace(old, new, 1)
elif "initial: MatchEvent? = null" not in source:
    raise SystemExit("MatchEventEditor signature block missing")

source = source.replace('''        title = { Text("Add Match Event") },''',
                        '''        title = { Text(if (initial == null) "Add Match Event" else "Edit Match Event") },''', 1)
source = source.replace('''                Text("Add Event")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } }''',
                        '''                Text(if (initial == null) "Add Event" else "Save Changes")
            }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } }''', 1)

main.write_text(source, encoding="utf-8")
print("Match event history edit support applied.")
