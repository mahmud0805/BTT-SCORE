#!/usr/bin/env python3
"""Add verified Firebase custom-claim admin login UI."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text(encoding="utf-8")

imp = "import androidx.compose.ui.text.input.PasswordVisualTransformation"
if imp not in s:
    anchor = "import androidx.compose.ui.text.input.KeyboardType"
    if anchor not in s:
        raise SystemExit("KeyboardType import anchor missing")
    s = s.replace(anchor, anchor + "\\n" + imp, 1)

old = '''                else -> Column(Modifier.padding(padding).fillMaxSize().padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    SimpleScreen("Settings", "Team: BSI TECH TITANS\\\\nTheme: Black + White + Electric Blue\\\\nRating: Automatic only")
                    Text(cloudState, color = if (cloudReady) Color(0xFF42D392) else Color(0xFFFFC857), fontSize = 12.sp)
                    Text("Normal users have read-only team access. Admin controls are protected and await secure admin provisioning.", color = Color.LightGray, fontSize = 12.sp)
                }'''
new = '''                else -> AdminAccessScreen(firebase, cloudState, cloudReady, Modifier.padding(padding))'''
if old not in s:
    # The source contains a literal escaped newline sequence in the Settings copy;
    # locate the branch by stable surrounding structure and replace only that branch.
    start = s.find('                else -> Column(Modifier.padding(padding).fillMaxSize().padding(20.dp)')
    if start < 0:
        raise SystemExit("Settings branch not found; refusing to patch")
    end = s.find("\\n            }", start)
    if end < 0:
        raise SystemExit("Settings branch end not found; refusing to patch")
    s = s[:start] + new + s[end:]
else:
    s = s.replace(old, new, 1)

screen = r'''@Composable
private fun AdminAccessScreen(
    firebase: FirebaseRepository,
    cloudState: String,
    cloudReady: Boolean,
    modifier: Modifier = Modifier
) {
    var adminId by remember { mutableStateOf("bttscore110") }
    var password by remember { mutableStateOf("") }
    var isAdmin by remember { mutableStateOf(false) }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }

    Column(
        modifier.fillMaxSize().padding(18.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp)
    ) {
        Text("SETTINGS", color = Color(0xFF62BCFF), fontSize = 11.sp, fontWeight = FontWeight.ExtraBold)
        Text("BTT SCORE", color = SoftWhite, fontSize = 27.sp, fontWeight = FontWeight.Black)
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)), shape = RoundedCornerShape(18.dp)) {
            Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("CLOUD STATUS", color = Color(0xFF62BCFF), fontSize = 11.sp, fontWeight = FontWeight.Bold)
                Text(cloudState, color = if (cloudReady) Color(0xFF42D392) else Color(0xFFFFC857), fontSize = 12.sp)
                Text("Normal users can view team information. Only a verified Firebase Admin account can receive admin authorization.", color = Color(0xFFB7C8D9), fontSize = 12.sp, lineHeight = 18.sp)
            }
        }
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)), shape = RoundedCornerShape(18.dp)) {
            Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("ADMIN LOGIN", color = Color(0xFF62BCFF), fontSize = 11.sp, fontWeight = FontWeight.ExtraBold)
                if (!isAdmin) {
                    OutlinedTextField(
                        value = adminId, onValueChange = { adminId = it },
                        modifier = Modifier.fillMaxWidth(), label = { Text("Admin ID") },
                        singleLine = true, enabled = !busy
                    )
                    OutlinedTextField(
                        value = password, onValueChange = { password = it },
                        modifier = Modifier.fillMaxWidth(), label = { Text("Admin password") },
                        singleLine = true, enabled = !busy,
                        visualTransformation = PasswordVisualTransformation(),
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password)
                    )
                    Button(
                        onClick = {
                            busy = true
                            message = "Verifying admin account…"
                            firebase.signInAdmin(adminId, password,
                                onReady = {
                                    isAdmin = true
                                    busy = false
                                    password = ""
                                    message = "Admin identity verified. Protected admin access is active."
                                },
                                onError = { error ->
                                    busy = false
                                    message = error
                                }
                            )
                        },
                        enabled = cloudReady && !busy && adminId.isNotBlank() && password.isNotBlank(),
                        modifier = Modifier.fillMaxWidth()
                    ) { Text(if (busy) "VERIFYING…" else "SECURE ADMIN LOGIN") }
                } else {
                    Text("Admin identity verified for this session.", color = Color(0xFF42D392), fontSize = 13.sp)
                    OutlinedButton(
                        onClick = {
                            busy = true
                            firebase.signOutAdmin {
                                isAdmin = false
                                busy = false
                                message = "Signed out from admin session."
                            }
                        },
                        enabled = !busy,
                        modifier = Modifier.fillMaxWidth()
                    ) { Text("ADMIN LOGOUT") }
                }
                if (message.isNotBlank()) Text(message, color = Color(0xFFB7C8D9), fontSize = 12.sp)
            }
        }
        Text("Admin sign-in is verified using the Firebase custom claim (admin=true). A matching ID and password alone are not sufficient.", color = Color(0xFF8299B0), fontSize = 11.sp, lineHeight = 16.sp)
    }
}

'''
if "private fun AdminAccessScreen(" not in s:
    marker = "@Composable\\nprivate fun ReportScreen("
    if marker not in s:
        marker = "@Composable\nprivate fun ReportScreen("
    if marker not in s:
        raise SystemExit("ReportScreen insertion point missing")
    s = s.replace(marker, screen + marker, 1)

main.write_text(s, encoding="utf-8")
print("Firebase custom-claim Admin Login UI added.")
