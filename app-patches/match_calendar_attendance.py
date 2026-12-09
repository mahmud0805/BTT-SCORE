#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
repo = root / "app/src/main/java/com/bttscore/app/FirebaseRepository.kt"
s = main.read_text(encoding="utf-8")
r = repo.read_text(encoding="utf-8")

# Persist attendance as part of the existing match document.
marker = '    val substitutionLog: List<String> = emptyList()\n'
if marker in s and 'val attendance: Map<String, String>' not in s:
    s = s.replace(marker, '    val substitutionLog: List<String> = emptyList(),\n    val attendance: Map<String, String> = emptyMap()\n', 1)
elif 'val attendance: Map<String, String>' not in s:
    raise SystemExit("MatchRecord model marker not found")

old_read = '''                    (doc.get("substitutionLog") as? List<*>)?.mapNotNull { it as? String } ?: emptyList())'''
new_read = '''                    (doc.get("substitutionLog") as? List<*>)?.mapNotNull { it as? String } ?: emptyList(),
                    attendance = (doc.get("attendance") as? Map<*, *>)?.mapNotNull { (key, value) ->
                        val playerKey = key as? String
                        val attendanceValue = value as? String
                        if (playerKey != null && attendanceValue != null) playerKey to attendanceValue else null
                    }?.toMap() ?: emptyMap())'''
if old_read in r:
    r = r.replace(old_read, new_read, 1)
elif 'attendance = (doc.get("attendance")' not in r:
    raise SystemExit("Match attendance read marker not found")

old_write = '''                "clockState" to m.clockState, "period" to m.period, "substitutionLog" to m.substitutionLog
            )'''
new_write = '''                "clockState" to m.clockState, "period" to m.period, "substitutionLog" to m.substitutionLog,
                "attendance" to m.attendance
            )'''
if old_write in r:
    r = r.replace(old_write, new_write, 1)
elif '"attendance" to m.attendance' not in r:
    raise SystemExit("Match attendance write marker not found")

# Add Calendar and attendance editor state to protected admin dashboard.
old_tabs = 'listOf("Players", "Availability", "Matches", "Live Score", "Rewards", "Reports")'
new_tabs = 'listOf("Players", "Availability", "Matches", "Calendar", "Live Score", "Rewards", "Reports")'
if old_tabs in s: s = s.replace(old_tabs, new_tabs, 1)
elif new_tabs not in s: raise SystemExit("Admin tabs marker not found")

old_state = '    var lineupMatch by remember { mutableStateOf<MatchRecord?>(null) }\n'
new_state = old_state + '    var attendanceMatch by remember { mutableStateOf<MatchRecord?>(null) }\n'
if old_state in s and 'var attendanceMatch by remember' not in s:
    s = s.replace(old_state, new_state, 1)
elif 'var attendanceMatch by remember' not in s:
    raise SystemExit("Admin attendance state marker not found")

# Calendar view: scheduled/live fixtures first, completed matches afterwards.
branch = '''            } else if (section == "Live Score") {'''
calendar = '''            } else if (section == "Calendar") {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                    Column {
                        Text("MATCH CALENDAR", color = Color(0xFFB7C8D9), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                        Text("Fixtures, venues and attendance", color = Color(0xFF9FB4C9), fontSize = 10.sp)
                    }
                    Button(onClick = { showAddMatch = true }) { Text("+ MATCH") }
                }
                val calendarMatches = matches.sortedWith(
                    compareBy<MatchRecord> { if (it.status.equals("Completed", true)) 1 else 0 }
                        .thenBy { it.date }
                )
                if (calendarMatches.isEmpty()) Text("No fixtures scheduled yet.", color = SoftWhite)
                LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(calendarMatches, key = { it.id }) { match ->
                        val present = match.attendance.values.count { it == "PRESENT" }
                        val marked = match.attendance.size
                        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)), shape = RoundedCornerShape(14.dp)) {
                            Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                                Row(verticalAlignment = Alignment.CenterVertically) {
                                    Text("BTT vs " + match.opponent, Modifier.weight(1f), color = SoftWhite, fontWeight = FontWeight.Bold)
                                    Text(match.status.uppercase(), color = if (match.status.equals("Completed", true)) Color(0xFF9FB4C9) else Color(0xFF42D392), fontSize = 9.sp, fontWeight = FontWeight.Bold)
                                }
                                Text(match.date + " • " + match.homeAway, color = Color(0xFF70C8FF), fontSize = 12.sp, fontWeight = FontWeight.SemiBold)
                                Text(match.venue, color = Color(0xFF9FB4C9), fontSize = 11.sp)
                                Text("Attendance: " + present + " present • " + marked + "/" + players.size + " marked", color = Color(0xFFB7C8D9), fontSize = 10.sp)
                                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                    OutlinedButton(onClick = { attendanceMatch = match }, modifier = Modifier.weight(1f)) { Text("ATTENDANCE", fontSize = 10.sp) }
                                    TextButton(onClick = { editingMatch = match }) { Text("EDIT") }
                                }
                            }
                        }
                    }
                }
'''
if branch in s and 'MATCH CALENDAR' not in s:
    s = s.replace(branch, calendar + branch, 1)
elif 'MATCH CALENDAR' not in s:
    raise SystemExit("Admin calendar insertion marker not found")

# Admin attendance editor dialog; all edits are saved through the existing admin-only match write path.
anchor = '    lineupMatch?.let { selected ->\n'
dialog = '''    attendanceMatch?.let { selected ->
        MatchAttendanceEditor(
            match = selected,
            players = players,
            onDismiss = { attendanceMatch = null },
            onSave = { attendance ->
                val updated = matches.map { if (it.id == selected.id) it.copy(attendance = attendance) else it }
                busy = true
                firebase.replaceMatches(updated,
                    onDone = { onMatchesSaved(updated); busy = false; message = "Attendance saved for " + selected.opponent + "."; attendanceMatch = null },
                    onError = { busy = false; message = it })
            }
        )
    }
'''
if anchor in s and 'MatchAttendanceEditor(' not in s:
    s = s.replace(anchor, dialog + anchor, 1)
elif 'MatchAttendanceEditor(' not in s:
    raise SystemExit("Attendance dialog insertion marker not found")

# Public match cards show the recorded attendance summary.
old_public = '''                            Text(match.venue, color = Color.LightGray, fontSize = 13.sp)
                            Row(horizontalArrangement = Arrangement.End, modifier = Modifier.fillMaxWidth()) {'''
new_public = '''                            Text(match.venue, color = Color.LightGray, fontSize = 13.sp)
                            if (match.attendance.isNotEmpty()) {
                                Text("Squad attendance: " + match.attendance.values.count { it == "PRESENT" } + " present / " + match.attendance.size + " marked",
                                    color = Color(0xFF70C8FF), fontSize = 10.sp)
                            }
                            Row(horizontalArrangement = Arrangement.End, modifier = Modifier.fillMaxWidth()) {'''
if old_public in s: s = s.replace(old_public, new_public, 1)
elif 'Squad attendance:' not in s: raise SystemExit("Public attendance summary marker not found")

# Standalone attendance editor component.
marker_fn = '@Composable\nprivate fun PlayerAvailabilityEditor('
editor = r'''@Composable
private fun MatchAttendanceEditor(
    match: MatchRecord,
    players: List<Player>,
    onDismiss: () -> Unit,
    onSave: (Map<String, String>) -> Unit
) {
    var attendance by remember(match.id) { mutableStateOf(match.attendance) }
    val presentCount = attendance.values.count { it == "PRESENT" }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Attendance • BTT vs " + match.opponent) },
        text = {
            Column(
                Modifier.fillMaxWidth().heightIn(max = 520.dp).verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(5.dp)
            ) {
                Text(match.date + " • " + match.venue, color = Color(0xFF70C8FF), fontSize = 11.sp)
                Text(presentCount.toString() + " present • " + players.size + " squad players", color = Color(0xFF9FB4C9), fontSize = 11.sp)
                players.sortedBy { it.number.toIntOrNull() ?: 999 }.forEach { player ->
                    val key = player.id.toString()
                    val checked = attendance[key] == "PRESENT"
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(
                            checked = checked,
                            onCheckedChange = { isPresent ->
                                attendance = attendance + (key to if (isPresent) "PRESENT" else "ABSENT")
                            }
                        )
                        Column(Modifier.weight(1f)) {
                            Text("#" + player.number + "  " + player.name, color = SoftWhite, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                            Text(if (checked) "PRESENT" else if (attendance[key] == "ABSENT") "ABSENT" else "NOT MARKED",
                                color = if (checked) Color(0xFF42D392) else Color(0xFF9FB4C9), fontSize = 9.sp)
                        }
                    }
                }
                Text("Unchecked players are recorded as absent when you save.", color = Color(0xFF8299B0), fontSize = 10.sp)
            }
        },
        confirmButton = { TextButton(onClick = {
            val complete = players.associate { it.id.toString() to (attendance[it.id.toString()] ?: "ABSENT") }
            onSave(complete)
        }) { Text("SAVE ATTENDANCE") } },
        dismissButton = { TextButton(onClick = onDismiss) { Text("CANCEL") } }
    )
}

'''
if marker_fn in s and 'private fun MatchAttendanceEditor(' not in s:
    s = s.replace(marker_fn, editor + marker_fn, 1)
elif 'private fun MatchAttendanceEditor(' not in s:
    raise SystemExit("PlayerAvailabilityEditor insertion marker not found")

main.write_text(s, encoding="utf-8")
repo.write_text(r, encoding="utf-8")
print("Match calendar and squad attendance patches applied.")
