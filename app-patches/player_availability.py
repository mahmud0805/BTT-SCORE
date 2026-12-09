#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text(encoding="utf-8")

old = '''    val userId: String = "",
    val accountType: String = "GUEST"
)'''
new = '''    val userId: String = "",
    val accountType: String = "GUEST",
    val availabilityStatus: String = "Available",
    val availabilityNote: String = "",
    val expectedReturn: String = ""
)'''
if old in s:
    s = s.replace(old, new, 1)
elif 'val availabilityStatus: String = "Available"' not in s:
    raise SystemExit("Player model insertion marker not found")

old = '''                o.optString("userId", ""), o.optString("accountType", "GUEST")
            )'''
new = '''                o.optString("userId", ""), o.optString("accountType", "GUEST"),
                o.optString("availabilityStatus", "Available"),
                o.optString("availabilityNote", ""), o.optString("expectedReturn", "")
            )'''
if old in s:
    s = s.replace(old, new, 1)
elif 'o.optString("availabilityStatus", "Available")' not in s:
    raise SystemExit("Local player load marker not found")

old = '''            .put("userId", p.userId).put("accountType", p.accountType))'''
new = '''            .put("userId", p.userId).put("accountType", p.accountType)
            .put("availabilityStatus", p.availabilityStatus)
            .put("availabilityNote", p.availabilityNote).put("expectedReturn", p.expectedReturn))'''
if old in s:
    s = s.replace(old, new, 1)
elif '.put("availabilityStatus", p.availabilityStatus)' not in s:
    raise SystemExit("Local player save marker not found")

# Add Availability to protected admin dashboard.
old = 'listOf("Players", "Matches", "Live Score", "Rewards", "Reports").forEach { item ->'
new = 'listOf("Players", "Availability", "Matches", "Live Score", "Rewards", "Reports").forEach { item ->'
if old in s: s = s.replace(old, new, 1)
elif 'listOf("Players", "Availability"' not in s: raise SystemExit("Admin tabs marker not found")

old = '''            } else if (section == "Matches") {'''
new = '''            } else if (section == "Availability") {
                Text("PLAYER AVAILABILITY • INJURY & SUSPENSION", color = Color(0xFFB7C8D9), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                Text("Update squad fitness status. Everyone can view availability; only authorized admins can edit it.", color = Color(0xFF9FB4C9), fontSize = 11.sp)
                LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(players, key = { it.id }) { player ->
                        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)), shape = RoundedCornerShape(14.dp)) {
                            Row(Modifier.fillMaxWidth().padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                    Text("#" + player.number + "  " + player.name, color = SoftWhite, fontWeight = FontWeight.Bold)
                                    Text(player.availabilityStatus.uppercase(), color = when (player.availabilityStatus) {
                                        "Available" -> Color(0xFF42D392)
                                        "Doubtful" -> Color(0xFFFFC857)
                                        "Injured" -> Color(0xFFFF7777)
                                        else -> Color(0xFFFFA45B)
                                    }, fontSize = 10.sp, fontWeight = FontWeight.ExtraBold)
                                    if (player.availabilityNote.isNotBlank()) Text(player.availabilityNote, color = Color(0xFF9FB4C9), fontSize = 11.sp)
                                    if (player.expectedReturn.isNotBlank()) Text("Expected return: " + player.expectedReturn, color = Color(0xFF8299B0), fontSize = 10.sp)
                                }
                                TextButton(onClick = { availabilityPlayer = player }) { Text("UPDATE") }
                            }
                        }
                    }
                }
            } else if (section == "Matches") {'''
if old in s: s = s.replace(old, new, 1)
elif 'PLAYER AVAILABILITY • INJURY & SUSPENSION' not in s: raise SystemExit("Admin Matches branch marker not found")

# Add dialog state beside the existing admin screen state.
old = '    var editingPlayer by remember { mutableStateOf<Player?>(null) }\n'
new = old + '    var availabilityPlayer by remember { mutableStateOf<Player?>(null) }\n'
if old in s and 'var availabilityPlayer by remember' not in s:
    s = s.replace(old, new, 1)
elif 'var availabilityPlayer by remember' not in s:
    raise SystemExit("Admin state marker not found")

# Add the dialog before the add-player editor.
old = '    if (showAddPlayer && isAdmin) AdminPlayerEditor('
new = '''    availabilityPlayer?.let { selected ->
        PlayerAvailabilityEditor(
            player = selected,
            onDismiss = { availabilityPlayer = null },
            onConfirm = { status, note, returnDate ->
                val updated = players.map { player ->
                    if (player.id == selected.id) player.copy(
                        availabilityStatus = status,
                        availabilityNote = note,
                        expectedReturn = returnDate
                    ) else player
                }
                busy = true
                firebase.updatePlayerAvailability(selected.id, status, note, returnDate,
                    onDone = {
                        onPlayersSaved(updated)
                        busy = false
                        message = "Availability updated for " + selected.name + "."
                        availabilityPlayer = null
                    },
                    onError = { error ->
                        busy = false
                        message = error
                    })
            }
        )
    }

    if (showAddPlayer && isAdmin) AdminPlayerEditor('''
if old in s: s = s.replace(old, new, 1)
elif 'PlayerAvailabilityEditor(' not in s: raise SystemExit("Admin add-player dialog marker not found")

# Public squad list shows the status without giving read-only users edit controls.
old = '''                            Text(player.position.uppercase(), color = Color(0xFF8EA7BF), fontSize = 10.sp, fontWeight = FontWeight.Bold)
                        }
                        Text("PROFILE  ›",'''
new = '''                            Text(player.position.uppercase(), color = Color(0xFF8EA7BF), fontSize = 10.sp, fontWeight = FontWeight.Bold)
                            Text(player.availabilityStatus.uppercase(), color = when (player.availabilityStatus) {
                                "Available" -> Color(0xFF42D392)
                                "Doubtful" -> Color(0xFFFFC857)
                                "Injured" -> Color(0xFFFF7777)
                                else -> Color(0xFFFFA45B)
                            }, fontSize = 9.sp, fontWeight = FontWeight.ExtraBold)
                        }
                        Text("PROFILE  ›",'''
if old in s: s = s.replace(old, new, 1)
elif 'player.availabilityStatus.uppercase()' not in s: raise SystemExit("Squad player card marker not found")

# Include injury/availability details in the public player profile dialog.
old = '''                    HorizontalDivider(color = Color(0xFF34485E))
                    Text("Career statistics will appear here as verified match data is recorded.",'''
new = '''                    HorizontalDivider(color = Color(0xFF34485E))
                    Text("AVAILABILITY", color = Color(0xFF8EA7BF), fontSize = 10.sp, fontWeight = FontWeight.Bold)
                    Text(player.availabilityStatus, color = when (player.availabilityStatus) {
                        "Available" -> Color(0xFF42D392)
                        "Doubtful" -> Color(0xFFFFC857)
                        "Injured" -> Color(0xFFFF7777)
                        else -> Color(0xFFFFA45B)
                    }, fontWeight = FontWeight.Bold)
                    if (player.availabilityNote.isNotBlank()) Text(player.availabilityNote, color = Color(0xFFB7C8D9), fontSize = 12.sp)
                    if (player.expectedReturn.isNotBlank()) Text("Expected return: " + player.expectedReturn, color = Color(0xFF9FB4C9), fontSize = 11.sp)
                    HorizontalDivider(color = Color(0xFF34485E))
                    Text("Career statistics will appear here as verified match data is recorded.",'''
if old in s: s = s.replace(old, new, 1)
elif 'Text("AVAILABILITY"' not in s: raise SystemExit("Public player profile marker not found")

# Insert reusable editor before AdminPlayerEditor.
marker = '@Composable\nprivate fun AdminPlayerEditor('
editor = r'''@Composable
private fun PlayerAvailabilityEditor(
    player: Player,
    onDismiss: () -> Unit,
    onConfirm: (String, String, String) -> Unit
) {
    var status by remember(player.id) { mutableStateOf(player.availabilityStatus) }
    var note by remember(player.id) { mutableStateOf(player.availabilityNote) }
    var returnDate by remember(player.id) { mutableStateOf(player.expectedReturn) }
    val statuses = listOf("Available", "Doubtful", "Injured", "Suspended")
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Availability • " + player.name) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(7.dp)) {
                Text("PLAYER STATUS", color = Color(0xFF62BCFF), fontSize = 10.sp, fontWeight = FontWeight.ExtraBold)
                statuses.forEach { option ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        RadioButton(selected = status == option, onClick = { status = option })
                        Text(option, color = SoftWhite)
                    }
                }
                OutlinedTextField(
                    value = note, onValueChange = { if (it.length <= 180) note = it },
                    label = { Text("Injury / suspension note (optional)") },
                    modifier = Modifier.fillMaxWidth(), minLines = 2, maxLines = 3
                )
                OutlinedTextField(
                    value = returnDate, onValueChange = { if (it.length <= 30) returnDate = it },
                    label = { Text("Expected return (e.g. 20 Dec 2026)") },
                    modifier = Modifier.fillMaxWidth(), singleLine = true
                )
                Text("Keep medical details brief. Do not enter private diagnoses.", color = Color(0xFF8299B0), fontSize = 10.sp)
            }
        },
        confirmButton = {
            TextButton(onClick = { onConfirm(status, note.trim(), returnDate.trim()) }) { Text("SAVE STATUS") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("CANCEL") } }
    )
}

'''
if marker in s and 'private fun PlayerAvailabilityEditor(' not in s:
    s = s.replace(marker, editor + marker, 1)
elif 'private fun PlayerAvailabilityEditor(' not in s:
    raise SystemExit("AdminPlayerEditor insertion marker not found")

main.write_text(s, encoding="utf-8")
print("Player availability, injury and suspension UI patch applied.")
