from pathlib import Path
import sys
project = Path(sys.argv[1])
main = project / "app/src/main/java/com/bttscore/app/MainActivity.kt"
manifest = project / "app/src/main/AndroidManifest.xml"
s = main.read_text()
old = """    var matchEvents by remember { mutableStateOf(loadMatchEvents(context)) }

    MaterialTheme"""
new = """    var matchEvents by remember { mutableStateOf(loadMatchEvents(context)) }
    val firebase = remember { FirebaseRepository() }
    var cloudState by remember { mutableStateOf("Connecting to BTT cloud…") }
    var cloudReady by remember { mutableStateOf(false) }

    DisposableEffect(firebase) {
        var playerListener: com.google.firebase.firestore.ListenerRegistration? = null
        var matchListener: com.google.firebase.firestore.ListenerRegistration? = null
        firebase.signInAnonymously(
            onReady = {
                cloudReady = true
                cloudState = "Cloud connected"
                playerListener = firebase.listenPlayers(
                    onData = { players = it; savePlayers(context, it) },
                    onError = { cloudState = "Cloud sync issue: " + it }
                )
                matchListener = firebase.listenMatches(
                    onData = { matches = it; saveMatches(context, it) },
                    onError = { cloudState = "Cloud sync issue: " + it }
                )
            },
            onError = { cloudState = "Offline mode • " + it }
        )
        onDispose {
            playerListener?.remove()
            matchListener?.remove()
        }
    }

    MaterialTheme"""
if "val firebase = remember { FirebaseRepository() }" not in s:
    if old not in s: raise SystemExit("Cannot locate BttScoreApp insertion point")
    s = s.replace(old, new, 1)
s = s.replace('listOf("Home", "Matches", "Squad", "Contact", "Settings")',
              'listOf("Home", "Matches", "Squad", "Report", "Contact", "Settings")')
s = s.replace('''                "Contact" -> ContactScreen(Modifier.padding(padding))
                "Squad" -> SquadScreen(''',
              '''                "Report" -> ReportScreen(firebase, cloudReady, Modifier.padding(padding))
                "Contact" -> ContactScreen(Modifier.padding(padding))
                "Squad" -> SquadScreen(''')
old_settings = '''                else -> SimpleScreen("Settings", "Team: BSI TECH TITANS\\\\nTheme: Black + White + Electric Blue\\\\nRating: Automatic only", Modifier.padding(padding))'''
new_settings = '''                else -> Column(Modifier.padding(padding).fillMaxSize().padding(20.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    SimpleScreen("Settings", "Team: BSI TECH TITANS\\\\nTheme: Black + White + Electric Blue\\\\nRating: Automatic only")
                    Text(cloudState, color = if (cloudReady) Color(0xFF42D392) else Color(0xFFFFC857), fontSize = 12.sp)
                    Text("Normal users have read-only team access. Admin controls are protected and await secure admin provisioning.", color = Color.LightGray, fontSize = 12.sp)
                }'''
s = s.replace(old_settings, new_settings)
report = r'''@Composable
private fun ReportScreen(firebase: FirebaseRepository, cloudReady: Boolean, modifier: Modifier = Modifier) {
    var category by remember { mutableStateOf("Incorrect player rating / statistics") }
    var message by remember { mutableStateOf("") }
    var status by remember { mutableStateOf("") }
    var sending by remember { mutableStateOf(false) }
    val categories = listOf("Incorrect player rating / statistics", "Incorrect match result", "App problem / bug", "Feature request", "Other suggestion")
    Column(modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("REPORT BOX", fontSize = 24.sp, fontWeight = FontWeight.Black)
        Text("Send feedback directly to the BTT SCORE admin team.", color = Color.LightGray, fontSize = 13.sp)
        Card(colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(16.dp)) {
            Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("Report category", fontWeight = FontWeight.SemiBold)
                categories.forEach { item ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        RadioButton(selected = category == item, onClick = { category = item })
                        Text(item, fontSize = 13.sp)
                    }
                }
                OutlinedTextField(value = message, onValueChange = { if (it.length <= 3000) message = it },
                    modifier = Modifier.fillMaxWidth(), label = { Text("Describe the issue or suggestion") }, minLines = 4)
                Button(onClick = {
                    sending = true; status = "Sending report…"
                    firebase.submitReport(category, message, onDone = {
                        sending = false; message = ""; status = "Report submitted successfully. Thank you!"
                    }, onError = { error -> sending = false; status = error })
                }, enabled = cloudReady && !sending && message.isNotBlank(), modifier = Modifier.fillMaxWidth()) {
                    Text(if (sending) "Sending…" else "Submit Report")
                }
                if (!cloudReady) Text("Waiting for secure cloud connection…", color = Color(0xFFFFC857), fontSize = 11.sp)
                if (status.isNotBlank()) Text(status, color = ElectricBlue, fontSize = 12.sp)
            }
        }
    }
}

'''
if "private fun ReportScreen(" not in s:
    marker = "@Composable\nprivate fun MatchManagementScreen("
    if marker not in s: raise SystemExit("Cannot locate ReportScreen insertion point")
    s = s.replace(marker, report + marker, 1)
main.write_text(s)
m = manifest.read_text()
if "android.permission.INTERNET" not in m:
    m = m.replace("<application ", '<uses-permission android:name="android.permission.INTERNET" />\n    <application ', 1)
manifest.write_text(m)
