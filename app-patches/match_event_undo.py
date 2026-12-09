from pathlib import Path
import sys
root=Path(sys.argv[1])
main=root/"app/src/main/java/com/bttscore/app/MainActivity.kt"
s=main.read_text(encoding="utf-8")
old='''            onAddEvent = { event ->
                onEventsSave(events + event.copy(id = (events.maxOfOrNull { it.id } ?: 0L) + 1L))
            },
            onStatusChange = { status ->'''
new='''            onAddEvent = { event ->
                onEventsSave(events + event.copy(id = (events.maxOfOrNull { it.id } ?: 0L) + 1L))
            },
            onRemoveEvent = { event ->
                onEventsSave(events.filterNot { it.id == event.id })
            },
            onStatusChange = { status ->'''
if old in s: s=s.replace(old,new,1)
elif 'onRemoveEvent = { event ->' not in s: raise SystemExit("MatchManagement callback insertion point missing")
old='''    onAddEvent: (MatchEvent) -> Unit,
    onStatusChange: (String) -> Unit,'''
new='''    onAddEvent: (MatchEvent) -> Unit,
    onRemoveEvent: (MatchEvent) -> Unit,
    onStatusChange: (String) -> Unit,'''
if old in s: s=s.replace(old,new,1)
elif 'onRemoveEvent: (MatchEvent) -> Unit' not in s: raise SystemExit("MatchLiveScreen signature insertion point missing")
old='''            Button(onClick = { showEventDialog = true }, modifier = Modifier.fillMaxWidth()) {
                Text("+ Add Match Event")
            }
'''
new='''            Button(onClick = { showEventDialog = true }, modifier = Modifier.fillMaxWidth()) {
                Text("+ Add Match Event")
            }
            if (events.isNotEmpty()) {
                OutlinedButton(
                    onClick = { events.maxByOrNull { it.id }?.let(onRemoveEvent) },
                    modifier = Modifier.fillMaxWidth()
                ) { Text("UNDO LAST EVENT") }
            }
'''
if old in s: s=s.replace(old,new,1)
elif "UNDO LAST EVENT" not in s: raise SystemExit("Add event button insertion point missing")
old='''                            Column(Modifier.weight(1f).padding(start = 12.dp)) {
                                Text(event.eventType, fontWeight = FontWeight.SemiBold)
                                Text(event.playerName, color = Color.LightGray, fontSize = 12.sp)
                            }
'''
new='''                            Column(Modifier.weight(1f).padding(start = 12.dp)) {
                                Text(event.eventType, fontWeight = FontWeight.SemiBold)
                                Text(event.playerName, color = Color.LightGray, fontSize = 12.sp)
                            }
                            if (!readOnly) {
                                TextButton(onClick = { onRemoveEvent(event) }) { Text("REMOVE") }
                            }
'''
if old in s: s=s.replace(old,new,1)
elif 'onRemoveEvent(event)' not in s: raise SystemExit("Event row insertion point missing")
main.write_text(s,encoding="utf-8")
print("Admin event undo and per-event removal controls added.")
