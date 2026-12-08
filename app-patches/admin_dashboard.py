#!/usr/bin/env python3
from pathlib import Path
import sys
root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text(encoding="utf-8")
old_branch = '''                else -> AdminAccessScreen(firebase, cloudState, cloudReady, Modifier.padding(padding))'''
new_branch = '''                else -> AdminAccessScreen(
                    firebase = firebase, cloudState = cloudState, cloudReady = cloudReady,
                    players = players, matches = matches,
                    onPlayersSaved = { updated -> players = updated; savePlayers(context, updated) },
                    onMatchesSaved = { updated -> matches = updated; saveMatches(context, updated) },
                    modifier = Modifier.padding(padding)
                )'''
if old_branch not in s: raise SystemExit("AdminAccessScreen call site not found")
s = s.replace(old_branch, new_branch, 1)
start = s.index("@Composable\nprivate fun AdminAccessScreen(")
end = s.index("@Composable\nprivate fun ReportScreen(", start)
replacement = r'''@Composable
private fun AdminAccessScreen(
    firebase: FirebaseRepository, cloudState: String, cloudReady: Boolean,
    players: List<Player>, matches: List<MatchRecord>,
    onPlayersSaved: (List<Player>) -> Unit, onMatchesSaved: (List<MatchRecord>) -> Unit,
    modifier: Modifier = Modifier
) {
    var adminId by remember { mutableStateOf("bttscore110") }
    var password by remember { mutableStateOf("") }
    var isAdmin by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    var section by remember { mutableStateOf("Players") }
    var editingPlayer by remember { mutableStateOf<Player?>(null) }
    var editingMatch by remember { mutableStateOf<MatchRecord?>(null) }
    var showAddPlayer by remember { mutableStateOf(false) }
    var showAddMatch by remember { mutableStateOf(false) }

    Column(modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("BTT SCORE • ADMIN", color = Color(0xFF62BCFF), fontSize = 11.sp, fontWeight = FontWeight.ExtraBold)
        Text(if (isAdmin) "Admin Dashboard" else "Secure Admin Access", color = SoftWhite, fontSize = 26.sp, fontWeight = FontWeight.Black)
        if (!isAdmin) {
            Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("CLOUD STATUS", color = Color(0xFF62BCFF), fontSize = 11.sp, fontWeight = FontWeight.Bold)
                    Text(cloudState, color = if (cloudReady) Color(0xFF42D392) else Color(0xFFFFC857), fontSize = 12.sp)
                    Text("Only the Firebase account carrying the admin=true custom claim can manage team data.", color = Color(0xFFB7C8D9), fontSize = 12.sp, lineHeight = 18.sp)
                }
            }
            Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("ADMIN LOGIN", color = Color(0xFF62BCFF), fontSize = 11.sp, fontWeight = FontWeight.ExtraBold)
                    OutlinedTextField(value = adminId, onValueChange = { adminId = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Admin ID") }, singleLine = true, enabled = !busy)
                    OutlinedTextField(value = password, onValueChange = { password = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Admin password") }, singleLine = true, enabled = !busy, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password))
                    Button(onClick = {
                        busy = true
                        message = "Verifying admin account…"
                        firebase.signInAdmin(adminId, password,
                            onReady = { isAdmin = true; busy = false; password = ""; message = "Admin verified. Cloud management is available." },
                            onError = { error -> busy = false; message = error })
                    }, enabled = cloudReady && !busy && adminId.isNotBlank() && password.isNotBlank(), modifier = Modifier.fillMaxWidth()) {
                        Text(if (busy) "VERIFYING…" else "SECURE ADMIN LOGIN")
                    }
                    if (message.isNotBlank()) Text(message, color = Color(0xFFB7C8D9), fontSize = 12.sp)
                }
            }
            Text("Do not share your admin password. Login is validated by Firebase custom claims and Firestore security rules.", color = Color(0xFF8299B0), fontSize = 11.sp, lineHeight = 16.sp)
        } else {
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                Text("Protected session active", color = Color(0xFF42D392), fontSize = 12.sp)
                OutlinedButton(onClick = { busy = true; firebase.signOutAdmin { isAdmin = false; busy = false; message = "Admin session ended." } }, enabled = !busy) { Text("LOG OUT") }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf("Players", "Matches").forEach { item ->
                    FilterChip(selected = section == item, onClick = { section = item }, label = { Text(item) })
                }
            }
            if (section == "Players") {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                    Text("TEAM ROSTER • " + players.size, color = Color(0xFFB7C8D9), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    Button(onClick = { showAddPlayer = true }) { Text("+ Add Player") }
                }
                LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(players, key = { it.id }) { player ->
                        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)), shape = RoundedCornerShape(14.dp)) {
                            Row(Modifier.fillMaxWidth().padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                Column(Modifier.weight(1f)) {
                                    Text("#" + player.number + "  " + player.name, color = SoftWhite, fontWeight = FontWeight.Bold)
                                    Text(player.position + " • " + player.accountType, color = Color(0xFF9FB4C9), fontSize = 11.sp)
                                }
                                TextButton(onClick = { editingPlayer = player }) { Text("EDIT") }
                            }
                        }
                    }
                }
            } else {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                    Text("MATCH SCHEDULE • " + matches.size, color = Color(0xFFB7C8D9), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    Button(onClick = { showAddMatch = true }) { Text("+ Add Match") }
                }
                LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(matches, key = { it.id }) { match ->
                        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)), shape = RoundedCornerShape(14.dp)) {
                            Row(Modifier.fillMaxWidth().padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                Column(Modifier.weight(1f)) {
                                    Text("BTT vs " + match.opponent, color = SoftWhite, fontWeight = FontWeight.Bold)
                                    Text(match.date + " • " + match.status, color = Color(0xFF9FB4C9), fontSize = 11.sp)
                                }
                                TextButton(onClick = { editingMatch = match }) { Text("EDIT") }
                            }
                        }
                    }
                }
            }
            if (message.isNotBlank()) Text(message, color = ElectricBlue, fontSize = 12.sp)
        }
    }

    if (showAddPlayer && isAdmin) AdminPlayerEditor(title = "Add Player", initial = null, onDismiss = { showAddPlayer = false },
        onConfirm = { name, number, position, accountType, userId ->
            val updated = players + Player((players.maxOfOrNull { it.id } ?: 0L) + 1L, name, number, position, userId, accountType)
            busy = true
            firebase.replacePlayers(updated, onDone = { onPlayersSaved(updated); busy = false; message = "Player saved to cloud."; showAddPlayer = false },
                onError = { busy = false; message = it })
        })
    editingPlayer?.let { selected ->
        AdminPlayerEditor(title = "Edit " + selected.name, initial = selected, onDismiss = { editingPlayer = null },
            onConfirm = { name, number, position, accountType, userId ->
                val updated = players.map { if (it.id == selected.id) selected.copy(name = name, number = number, position = position, accountType = accountType, userId = userId) else it }
                busy = true
                firebase.replacePlayers(updated, onDone = { onPlayersSaved(updated); busy = false; message = "Player changes saved."; editingPlayer = null },
                    onError = { busy = false; message = it })
            },
            onDelete = {
                val updated = players.filterNot { it.id == selected.id }
                busy = true
                firebase.replacePlayers(updated, onDone = { onPlayersSaved(updated); busy = false; message = "Player removed."; editingPlayer = null },
                    onError = { busy = false; message = it })
            })
    }
    if (showAddMatch && isAdmin) MatchEditor(title = "Create Match", initial = null, onDismiss = { showAddMatch = false },
        onConfirm = { opponent, date, venue, homeAway, status ->
            val updated = matches + MatchRecord((matches.maxOfOrNull { it.id } ?: 0L) + 1L, opponent, date, venue, homeAway, status)
            busy = true
            firebase.replaceMatches(updated, onDone = { onMatchesSaved(updated); busy = false; message = "Match saved to cloud."; showAddMatch = false },
                onError = { busy = false; message = it })
        })
    editingMatch?.let { selected ->
        MatchEditor(title = "Edit Match", initial = selected, onDismiss = { editingMatch = null },
            onConfirm = { opponent, date, venue, homeAway, status ->
                val updated = matches.map { if (it.id == selected.id) selected.copy(opponent = opponent, date = date, venue = venue, homeAway = homeAway, status = status) else it }
                busy = true
                firebase.replaceMatches(updated, onDone = { onMatchesSaved(updated); busy = false; message = "Match changes saved."; editingMatch = null },
                    onError = { busy = false; message = it })
            },
            onDelete = {
                val updated = matches.filterNot { it.id == selected.id }
                busy = true
                firebase.replaceMatches(updated, onDone = { onMatchesSaved(updated); busy = false; message = "Match removed."; editingMatch = null },
                    onError = { busy = false; message = it })
            })
    }
}


@Composable
private fun AdminPlayerEditor(
    title: String, initial: Player?, onDismiss: () -> Unit,
    onConfirm: (String, String, String, String, String) -> Unit,
    onDelete: (() -> Unit)? = null
) {
    var name by remember(initial) { mutableStateOf(initial?.name ?: "") }
    var number by remember(initial) { mutableStateOf(initial?.number ?: "") }
    var position by remember(initial) { mutableStateOf(initial?.position ?: "Forward") }
    var accountType by remember(initial) { mutableStateOf(initial?.accountType ?: "GUEST") }
    var userId by remember(initial) { mutableStateOf(initial?.userId ?: "") }
    val positions = listOf("Goalkeeper", "Defender", "Midfielder", "Forward")
    AlertDialog(
        onDismissRequest = onDismiss, title = { Text(title) },
        text = {
            Column(modifier = Modifier.heightIn(max = 520.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(name, { name = it }, label = { Text("Player name") }, singleLine = true)
                OutlinedTextField(number, { number = it }, label = { Text("Jersey number") }, singleLine = true)
                Text("Player account type", fontWeight = FontWeight.SemiBold)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    listOf("GUEST", "REGISTERED").forEach { type ->
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            RadioButton(selected = accountType == type, onClick = { accountType = type })
                            Text(if (type == "GUEST") "Guest Player" else "Registered Player")
                        }
                    }
                }
                if (accountType == "REGISTERED") {
                    OutlinedTextField(userId, { userId = it }, label = { Text("Unique Player User ID") }, singleLine = true)
                    Text("This links the roster entry to a separately registered player account.", color = Color.Gray, fontSize = 11.sp)
                } else Text("Guest players do not need an account or User ID.", color = Color.Gray, fontSize = 11.sp)
                Text("Position", fontWeight = FontWeight.SemiBold)
                positions.forEach { p ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        RadioButton(selected = position == p, onClick = { position = p })
                        Text(p)
                    }
                }
            }
        },
        confirmButton = {
            TextButton(enabled = name.isNotBlank() && number.isNotBlank() && (accountType == "GUEST" || userId.isNotBlank()),
                onClick = { onConfirm(name.trim().uppercase(), number.trim(), position, accountType, if (accountType == "REGISTERED") userId.trim() else "") }) {
                Text("Save Player")
            }
        },
        dismissButton = {
            Row(verticalAlignment = Alignment.CenterVertically) {
                if (onDelete != null) TextButton(onClick = onDelete) { Text("Delete", color = Color(0xFFFF6B6B)) }
                TextButton(onClick = onDismiss) { Text("Cancel") }
            }
        }
    )
}


'''
s = s[:start] + replacement + s[end:]
main.write_text(s, encoding="utf-8")
print("Admin dashboard with cloud-backed player and match CRUD integrated.")
