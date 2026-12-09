import sys
from pathlib import Path
root = Path(sys.argv[1])
p = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = p.read_text(encoding="utf-8")
s = s.replace('listOf("Home", "Notifications", "Team Hub",', 'listOf("Home", "Notifications", "Account", "Team Hub",', 1)
s = s.replace('''                "Notifications" -> NotificationCenterScreen(notifications, onClear = {
                    notifications = emptyList(); saveBttNotifications(context, notifications)
                }, modifier = Modifier.padding(padding))
                "Matches"''','''                "Notifications" -> NotificationCenterScreen(notifications, onClear = {
                    notifications = emptyList(); saveBttNotifications(context, notifications)
                }, modifier = Modifier.padding(padding))
                "Account" -> PlayerAccountScreen(firebase, context, Modifier.padding(padding))
                "Matches"''',1)
if "private fun PlayerAccountScreen(" not in s:
    marker = "@Composable\nprivate fun NotificationCenterScreen("
    screen = r'''@Composable
private fun PlayerAccountScreen(firebase: FirebaseRepository, context: Context, modifier: Modifier = Modifier) {
    var email by remember { mutableStateOf(firebase.currentUserEmail()) }
    var password by remember { mutableStateOf("") }
    var loginEmail by remember { mutableStateOf("") }
    var loginPassword by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    val guest = firebase.isCurrentUserAnonymous()
    Column(modifier.fillMaxSize().background(Ink).padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("PLAYER ACCOUNT", color = Color(0xFF62BCFF), fontSize = 11.sp, fontWeight = FontWeight.ExtraBold)
        Text("Your BTT identity", color = SoftWhite, fontSize = 25.sp, fontWeight = FontWeight.Black)
        Surface(color = Panel, shape = RoundedCornerShape(16.dp), modifier = Modifier.fillMaxWidth()) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Text(if (guest) "GUEST ACCOUNT" else "PERMANENT ACCOUNT", color = if (guest) Color(0xFFFFC857) else Color(0xFF42D392), fontWeight = FontWeight.Bold)
                Text(if (guest) "Your current guest identity is saved on this device. Secure it with an email and password so you can sign in again later." else "Signed in as \${firebase.currentUserEmail()}", color = Color(0xFFB7C8D9), fontSize = 12.sp)
            }
        }
        if (guest) {
            Text("SECURE THIS GUEST ACCOUNT", color = ElectricBlue, fontWeight = FontWeight.Bold, fontSize = 12.sp)
            OutlinedTextField(value = email, onValueChange = { email = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Email address") }, singleLine = true, enabled = !busy)
            OutlinedTextField(value = password, onValueChange = { password = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Create password (minimum 6 characters)") }, singleLine = true, enabled = !busy, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password))
            Button(onClick = {
                busy = true
                firebase.linkCurrentAccount(email, password,
                    onDone = { busy = false; password = ""; message = "Account secured. Your existing player identity and UID are preserved." },
                    onError = { busy = false; message = it })
            }, enabled = !busy && email.isNotBlank() && password.length >= 6, modifier = Modifier.fillMaxWidth()) {
                Text(if (busy) "SECURING…" else "SAVE AS PERMANENT ACCOUNT")
            }
            Text("Your existing guest UID is linked, not replaced. This keeps UID-based team membership and player identity intact.", color = Color(0xFF8299B0), fontSize = 11.sp)
        } else {
            OutlinedButton(onClick = {
                busy = true
                firebase.sendPlayerPasswordReset(firebase.currentUserEmail(),
                    onDone = { busy = false; message = "Password reset email sent. Check your inbox." },
                    onError = { busy = false; message = it })
            }, enabled = !busy, modifier = Modifier.fillMaxWidth()) { Text("RESET MY PASSWORD") }
            OutlinedButton(onClick = {
                busy = true
                firebase.signOutAdmin { (context as? android.app.Activity)?.recreate() }
            }, enabled = !busy, modifier = Modifier.fillMaxWidth()) { Text("SIGN OUT") }
        }
        HorizontalDivider(color = Color(0xFF294057))
        Text("ALREADY HAVE AN ACCOUNT?", color = ElectricBlue, fontWeight = FontWeight.Bold, fontSize = 12.sp)
        OutlinedTextField(value = loginEmail, onValueChange = { loginEmail = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Registered email") }, singleLine = true, enabled = !busy)
        OutlinedTextField(value = loginPassword, onValueChange = { loginPassword = it }, modifier = Modifier.fillMaxWidth(), label = { Text("Password") }, singleLine = true, enabled = !busy, visualTransformation = PasswordVisualTransformation(), keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password))
        Button(onClick = {
            busy = true
            firebase.signInPlayerAccount(loginEmail, loginPassword,
                onDone = { (context as? android.app.Activity)?.recreate() },
                onError = { busy = false; message = it })
        }, enabled = !busy && loginEmail.isNotBlank() && loginPassword.isNotBlank(), modifier = Modifier.fillMaxWidth()) {
            Text(if (busy) "SIGNING IN…" else "SIGN IN TO EXISTING ACCOUNT")
        }
        OutlinedButton(onClick = {
            busy = true
            firebase.sendPlayerPasswordReset(loginEmail,
                onDone = { busy = false; message = "Password reset email sent. Check your inbox." },
                onError = { busy = false; message = it })
        }, enabled = !busy && loginEmail.isNotBlank(), modifier = Modifier.fillMaxWidth()) { Text("FORGOT PASSWORD? SEND RESET EMAIL") }
        Text("A reset link will be sent to the registered email address.", color = Color(0xFF8299B0), fontSize = 11.sp)
        if (message.isNotBlank()) Text(message, color = if (message.contains("sent", true) || message.contains("secured", true)) Color(0xFF42D392) else Color(0xFFFFC857), fontSize = 12.sp)
    }
}

'''
    if marker not in s: raise SystemExit("NotificationCenterScreen insertion marker missing")
    s = s.replace(marker, screen + marker, 1)
p.write_text(s, encoding="utf-8")
print("Player account lifecycle screen added.")
