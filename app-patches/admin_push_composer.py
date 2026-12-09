import sys
from pathlib import Path

root = Path(sys.argv[1])
repo = root / "app/src/main/java/com/bttscore/app/FirebaseRepository.kt"
r = repo.read_text(encoding="utf-8")
if "fun sendTeamNotification(" not in r:
    marker = "    fun signOutAdmin(onDone: () -> Unit) {"
    method = r'''    fun sendTeamNotification(title: String, body: String, onDone: (String) -> Unit, onError: (String) -> Unit) {
        val user = auth.currentUser
        val safeTitle = title.trim()
        val safeBody = body.trim()
        if (user == null || user.isAnonymous) { onError("Sign in with an authorized admin account first."); return }
        if (safeTitle.isBlank() || safeTitle.length > 80 || safeBody.isBlank() || safeBody.length > 220) {
            onError("Title must be 1–80 characters and message 1–220 characters."); return
        }
        user.getIdToken(true).addOnSuccessListener { token ->
            if (token.claims["admin"] != true) { onError("This account does not have BTT admin permission."); return@addOnSuccessListener }
            Thread {
                var connection: java.net.HttpURLConnection? = null
                try {
                    val url = java.net.URL("\${BuildConfig.SUPABASE_URL}/functions/v1/send-team-notification")
                    connection = (url.openConnection() as java.net.HttpURLConnection).apply {
                        requestMethod = "POST"
                        connectTimeout = 20000
                        readTimeout = 30000
                        doOutput = true
                        setRequestProperty("Content-Type", "application/json")
                        setRequestProperty("apikey", BuildConfig.SUPABASE_PUBLISHABLE_KEY)
                        setRequestProperty("x-firebase-token", token.token.orEmpty())
                    }
                    val payload = org.json.JSONObject().put("title", safeTitle).put("body", safeBody).toString()
                    connection.outputStream.use { it.write(payload.toByteArray(Charsets.UTF_8)) }
                    val code = connection.responseCode
                    val raw = (if (code in 200..299) connection.inputStream else connection.errorStream)
                        ?.bufferedReader()?.use { it.readText() }.orEmpty()
                    val json = org.json.JSONObject(raw)
                    if (code !in 200..299) throw IllegalStateException(json.optString("error", "Notification failed ($code)."))
                    onDone(json.optString("messageId", "Sent"))
                } catch (e: Exception) {
                    onError(e.localizedMessage ?: "Could not send team notification.")
                } finally { connection?.disconnect() }
            }.start()
        }.addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not verify admin session.") }
    }

'''
    if marker not in r: raise SystemExit("FirebaseRepository insertion marker missing")
    r = r.replace(marker, method + marker, 1)
    repo.write_text(r, encoding="utf-8")

main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text(encoding="utf-8")
if 'var pushTitle by remember' not in s:
    anchor = '    var showAddMatch by remember { mutableStateOf(false) }'
    if anchor not in s: raise SystemExit("Admin state insertion marker missing")
    s = s.replace(anchor, anchor + '''
    var pushTitle by remember { mutableStateOf("") }
    var pushBody by remember { mutableStateOf("") }
    var pushBusy by remember { mutableStateOf(false) }
    var pushMessage by remember { mutableStateOf("") }''', 1)
s = s.replace('listOf("Players", "Matches").forEach { item ->', 'listOf("Players", "Matches", "Notifications").forEach { item ->', 1)
s = s.replace('listOf("Players", "Availability", "Matches", "Calendar", "Live Score", "Rewards", "Reports").forEach { item ->',
              'listOf("Players", "Availability", "Matches", "Calendar", "Live Score", "Rewards", "Reports", "Notifications").forEach { item ->', 1)
s = s.replace('''else -> AdminAccessScreen(
                    firebase = firebase, cloudState = cloudState, cloudReady = cloudReady,''','''else -> AdminAccessScreen(
                    firebase = firebase, context = context, cloudState = cloudState, cloudReady = cloudReady,''',1)
s = s.replace('''private fun AdminAccessScreen(
    firebase: FirebaseRepository, cloudState: String, cloudReady: Boolean,''','''private fun AdminAccessScreen(
    firebase: FirebaseRepository, context: Context, cloudState: String, cloudReady: Boolean,''',1)
s = s.replace('''OutlinedButton(onClick = { busy = true; firebase.signOutAdmin { isAdmin = false; busy = false; message = "Admin session ended." } }, enabled = !busy) { Text("LOG OUT") }''',
              '''OutlinedButton(onClick = { busy = true; firebase.signOutAdmin { (context as? android.app.Activity)?.recreate() } }, enabled = !busy) { Text("LOG OUT") }''',1)

s = s.replace('''            if (section == "Players") {
                Row(Modifier.fillMaxWidth(),''','''            if (section == "Notifications") {
                Text("SEND TEAM ANNOUNCEMENT", color = Color(0xFF62BCFF), fontSize = 12.sp, fontWeight = FontWeight.ExtraBold)
                Text("This message will be sent to devices subscribed to the BTT team topic.", color = Color(0xFF9FB4C9), fontSize = 12.sp)
                OutlinedTextField(
                    value = pushTitle, onValueChange = { if (it.length <= 80) pushTitle = it },
                    modifier = Modifier.fillMaxWidth(), label = { Text("Notification title (max 80)") },
                    singleLine = true, enabled = !pushBusy
                )
                OutlinedTextField(
                    value = pushBody, onValueChange = { if (it.length <= 220) pushBody = it },
                    modifier = Modifier.fillMaxWidth(), label = { Text("Message (max 220)") },
                    minLines = 3, maxLines = 5, enabled = !pushBusy
                )
                Button(
                    onClick = {
                        pushBusy = true
                        pushMessage = "Verifying admin and sending…"
                        firebase.sendTeamNotification(pushTitle, pushBody,
                            onDone = { id -> pushBusy = false; pushMessage = "Sent successfully. Message ID: " + id; pushTitle = ""; pushBody = "" },
                            onError = { error -> pushBusy = false; pushMessage = error }
                        )
                    },
                    enabled = !pushBusy && pushTitle.isNotBlank() && pushBody.isNotBlank(),
                    modifier = Modifier.fillMaxWidth()
                ) { Text(if (pushBusy) "SENDING…" else "SEND TO ALL TEAM DEVICES") }
                if (pushMessage.isNotBlank()) Text(pushMessage, color = if (pushMessage.startsWith("Sent")) Color(0xFF42D392) else Color(0xFFFFC857), fontSize = 12.sp)
            } else if (section == "Players") {
                Row(Modifier.fillMaxWidth(),''', 1)
main.write_text(s, encoding="utf-8")
print("Secure admin notification composer added.")
