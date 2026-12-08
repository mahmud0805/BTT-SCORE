#!/usr/bin/env python3
from pathlib import Path
import sys
root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
repo = root / "app/src/main/java/com/bttscore/app/FirebaseRepository.kt"
s = main.read_text(encoding="utf-8")
# Add cloud match-event listener to app lifecycle.
s = s.replace(
'''        var matchListener: com.google.firebase.firestore.ListenerRegistration? = null
        firebase.signInAnonymously(''',
'''        var matchListener: com.google.firebase.firestore.ListenerRegistration? = null
        var eventListener: com.google.firebase.firestore.ListenerRegistration? = null
        firebase.signInAnonymously(''', 1)
s = s.replace(
'''                matchListener = firebase.listenMatches(
                    onData = { matches = it; saveMatches(context, it) },
                    onError = { cloudState = "Cloud sync issue: " + it }
                )
''',
'''                matchListener = firebase.listenMatches(
                    onData = { matches = it; saveMatches(context, it) },
                    onError = { cloudState = "Cloud sync issue: " + it }
                )
                eventListener = firebase.listenMatchEvents(
                    onData = { matchEvents = it; saveMatchEvents(context, it) },
                    onError = { cloudState = "Cloud event sync issue: " + it }
                )
''', 1)
s = s.replace('''            matchListener?.remove()
        }''','''            matchListener?.remove()
            eventListener?.remove()
        }''', 1)
# Admin screen receives shared match events and cloud-save callback.
s = s.replace(
'''                    players = players, matches = matches,
                    onPlayersSaved = { updated -> players = updated; savePlayers(context, updated) },
                    onMatchesSaved = { updated -> matches = updated; saveMatches(context, updated) },''',
'''                    players = players, matches = matches, events = matchEvents,
                    onPlayersSaved = { updated -> players = updated; savePlayers(context, updated) },
                    onMatchesSaved = { updated -> matches = updated; saveMatches(context, updated) },
                    onEventsSaved = { updated -> matchEvents = updated; saveMatchEvents(context, updated) },''', 1)
s = s.replace(
'''    players: List<Player>, matches: List<MatchRecord>,
    onPlayersSaved: (List<Player>) -> Unit, onMatchesSaved: (List<MatchRecord>) -> Unit,''',
'''    players: List<Player>, matches: List<MatchRecord>, events: List<MatchEvent>,
    onPlayersSaved: (List<Player>) -> Unit, onMatchesSaved: (List<MatchRecord>) -> Unit,
    onEventsSaved: (List<MatchEvent>) -> Unit,''', 1)
s = s.replace('''    var showAddMatch by remember { mutableStateOf(false) }

    Column(modifier''',
'''    var showAddMatch by remember { mutableStateOf(false) }
    var eventMatch by remember { mutableStateOf<MatchRecord?>(null) }
    var showEventEditor by remember { mutableStateOf(false) }

    Column(modifier''', 1)
s = s.replace('''                listOf("Players", "Matches").forEach { item ->''','''                listOf("Players", "Matches", "Live Score").forEach { item ->''', 1)
s = s.replace('''            } else {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                    Text("MATCH SCHEDULE • " + matches.size,''',
'''            } else if (section == "Matches") {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                    Text("MATCH SCHEDULE • " + matches.size,''', 1)
# Add live score section immediately after matches LazyColumn block, before message label.
needle = '''                }
            }
            if (message.isNotBlank()) Text(message, color = ElectricBlue, fontSize = 12.sp)
        }
    }

    if (showAddPlayer'''
replacement = '''                }
            } else {
                Text("ADMIN LIVE MATCH CONTROL", color = Color(0xFFB7C8D9), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                if (matches.isEmpty()) Text("Create a match first.", color = Color.LightGray)
                LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(matches, key = { it.id }) { match ->
                        val matchEvents = events.filter { it.matchId == match.id }
                        val bttGoals = matchEvents.count { it.eventType == "Goal" }
                        val oppGoals = matchEvents.count { it.eventType == "Opponent Goal" }
                        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)), shape = RoundedCornerShape(14.dp)) {
                            Row(Modifier.fillMaxWidth().padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                Column(Modifier.weight(1f)) {
                                    Text("BTT $bttGoals - $oppGoals " + match.opponent, color = SoftWhite, fontWeight = FontWeight.Bold)
                                    Text(match.date + " • " + match.status + " • " + matchEvents.size + " events", color = Color(0xFF9FB4C9), fontSize = 11.sp)
                                }
                                TextButton(onClick = { eventMatch = match }) { Text("MANAGE") }
                            }
                        }
                    }
                }
            }
            if (message.isNotBlank()) Text(message, color = ElectricBlue, fontSize = 12.sp)
        }
    }

    eventMatch?.let { selected ->
        val selectedEvents = events.filter { it.matchId == selected.id }
        AlertDialog(
            onDismissRequest = { eventMatch = null },
            title = { Text("Live events • BTT vs " + selected.opponent) },
            text = {
                Column(Modifier.heightIn(max = 420.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                    Text("Score: ${selectedEvents.count { it.eventType == "Goal" }} - ${selectedEvents.count { it.eventType == "Opponent Goal" }}", fontWeight = FontWeight.Bold)
                    if (selectedEvents.isEmpty()) Text("No events yet.")
                    selectedEvents.sortedBy { it.minute.toIntOrNull() ?: 0 }.forEach { event ->
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("${event.minute}'  ${event.eventType} • ${event.playerName}", Modifier.weight(1f), fontSize = 12.sp)
                            TextButton(onClick = {
                                val updated = events.filterNot { it.id == event.id }
                                busy = true
                                firebase.replaceMatchEvents(updated,
                                    onDone = { onEventsSaved(updated); busy = false; message = "Match event removed." },
                                    onError = { busy = false; message = it })
                            }, enabled = !busy) { Text("REMOVE") }
                        }
                    }
                }
            },
            confirmButton = { TextButton(onClick = { showEventEditor = true }) { Text("ADD EVENT") } },
            dismissButton = { TextButton(onClick = { eventMatch = null }) { Text("CLOSE") } }
        )
    }
    if (showEventEditor && eventMatch != null && isAdmin) {
        MatchEventEditor(players = players, onDismiss = { showEventEditor = false },
            onSave = { playerName, type, minute ->
                val updated = events + MatchEvent((events.maxOfOrNull { it.id } ?: 0L) + 1L, eventMatch!!.id, playerName, type, minute)
                busy = true
                firebase.replaceMatchEvents(updated,
                    onDone = { onEventsSaved(updated); busy = false; message = "Match event saved to cloud."; showEventEditor = false },
                    onError = { busy = false; message = it })
            })
    }

    if (showAddPlayer''';
if needle not in s: raise SystemExit("Could not locate Admin Dashboard insertion point for Live Score")
s = s.replace(needle, replacement, 1)
main.write_text(s, encoding="utf-8")

r = repo.read_text(encoding="utf-8")
marker = '''    private fun replaceCollection(
'''
methods = '''    fun listenMatchEvents(onData: (List<MatchEvent>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        return db.collection("matchEvents").addSnapshotListener { snapshot, error ->
            if (error != null) { onError(error.localizedMessage ?: "Match events sync failed"); return@addSnapshotListener }
            val rows = snapshot?.documents.orEmpty().mapNotNull { doc ->
                val id = doc.getLong("id") ?: doc.id.toLongOrNull() ?: return@mapNotNull null
                val matchId = doc.getLong("matchId") ?: return@mapNotNull null
                val playerName = doc.getString("playerName") ?: return@mapNotNull null
                MatchEvent(id, matchId, playerName, doc.getString("eventType") ?: "Goal", doc.getString("minute") ?: "")
            }
            onData(rows)
        }
    }

    fun replaceMatchEvents(events: List<MatchEvent>, onDone: () -> Unit, onError: (String) -> Unit) {
        val rows = events.map { event ->
            hashMapOf<String, Any>(
                "id" to event.id, "matchId" to event.matchId, "playerName" to event.playerName,
                "eventType" to event.eventType, "minute" to event.minute
            )
        }
        replaceCollection("matchEvents", rows, onDone, onError)
    }

'''
if marker not in r: raise SystemExit("Repository insertion marker missing")
r = r.replace(marker, methods + marker, 1)
repo.write_text(r, encoding="utf-8")
print("Cloud-synced match events and admin-only live event controls integrated.")
