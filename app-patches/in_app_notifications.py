import sys
from pathlib import Path
p=Path(sys.argv[1])/'app/src/main/java/com/bttscore/app/MainActivity.kt'
s=p.read_text()
if 'data class BttNotification' not in s:
    anchor='data class MatchEvent('
    insert='''data class BttNotification(val id: String, val title: String, val body: String, val createdAt: Long)

private fun loadBttNotifications(context: Context): List<BttNotification> {
    val raw = context.getSharedPreferences("btt_score", Context.MODE_PRIVATE).getString("notifications", null) ?: return emptyList()
    return try {
        val a = JSONArray(raw)
        (0 until a.length()).map { i ->
            val o = a.getJSONObject(i)
            BttNotification(o.optString("id"), o.optString("title"), o.optString("body"), o.optLong("createdAt"))
        }
    } catch (_: Exception) { emptyList() }
}
private fun saveBttNotifications(context: Context, items: List<BttNotification>) {
    val a = JSONArray()
    items.take(100).forEach { n ->
        a.put(JSONObject().put("id", n.id).put("title", n.title).put("body", n.body).put("createdAt", n.createdAt))
    }
    context.getSharedPreferences("btt_score", Context.MODE_PRIVATE).edit().putString("notifications", a.toString()).apply()
}

'''
    s=s.replace(anchor,insert+anchor)
s=s.replace('    var matchEvents by remember { mutableStateOf(loadMatchEvents(context)) }','''    var matchEvents by remember { mutableStateOf(loadMatchEvents(context)) }
    var notifications by remember { mutableStateOf(loadBttNotifications(context)) }
    var eventFeedInitialized by remember { mutableStateOf(false) }
    var previousMatchStatuses by remember { mutableStateOf<Map<Long, String>>(emptyMap()) }''')
s=s.replace('''                matchListener = firebase.listenMatches(
                    onData = { matches = it; saveMatches(context, it) },''','''                matchListener = firebase.listenMatches(
                    onData = { updated ->
                        if (previousMatchStatuses.isNotEmpty()) {
                            updated.filter { previousMatchStatuses[it.id] != null && previousMatchStatuses[it.id] != it.status }.forEach { m ->
                                val n = BttNotification("match-\${m.id}-\${m.status}-\${System.currentTimeMillis()}", "Match update", "BTT vs \${m.opponent}: \${m.status}", System.currentTimeMillis())
                                notifications = (listOf(n) + notifications).take(100); saveBttNotifications(context, notifications)
                            }
                        }
                        previousMatchStatuses = updated.associate { it.id to it.status }
                        matches = updated; saveMatches(context, updated)
                    },''')
s=s.replace('''                eventListener = firebase.listenMatchEvents(
                    onData = { matchEvents = it; saveMatchEvents(context, it) },''','''                eventListener = firebase.listenMatchEvents(
                    onData = { updated ->
                        if (eventFeedInitialized) {
                            val known = matchEvents.map { it.id }.toSet()
                            updated.filter { it.id !in known }.forEach { e ->
                                val n = BttNotification("event-\${e.id}", "Match event: \${e.eventType}", "\${e.playerName} • \${e.minute}", System.currentTimeMillis())
                                notifications = (listOf(n) + notifications).take(100); saveBttNotifications(context, notifications)
                            }
                        } else eventFeedInitialized = true
                        matchEvents = updated; saveMatchEvents(context, updated)
                    },''')
s=s.replace('listOf("Home", "Team Hub", "Tournaments", "Matches", "Progress", "Squad", "Players", "Report", "Contact", "Settings")','listOf("Home", "Notifications", "Team Hub", "Tournaments", "Matches", "Progress", "Squad", "Players", "Report", "Contact", "Settings")')
s=s.replace('''                "Home" -> HomeScreen(Modifier.padding(padding), players.size, matches.size) { selectedTab = "Team Hub" }
                "Matches"''','''                "Home" -> HomeScreen(Modifier.padding(padding), players.size, matches.size) { selectedTab = "Team Hub" }
                "Notifications" -> NotificationCenterScreen(notifications, onClear = {
                    notifications = emptyList(); saveBttNotifications(context, notifications)
                }, modifier = Modifier.padding(padding))
                "Matches"''')
anchor='@Composable\nprivate fun AdminAccessScreen('
screen='''@Composable
private fun NotificationCenterScreen(
    notifications: List<BttNotification>, onClear: () -> Unit, modifier: Modifier = Modifier
) {
    Column(modifier.fillMaxSize().background(Ink).padding(16.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
            Text("Notifications", color = SoftWhite, fontSize = 24.sp, fontWeight = FontWeight.Bold)
            TextButton(onClick = onClear, enabled = notifications.isNotEmpty()) { Text("Clear all") }
        }
        Text("Match events and status updates on this device", color = Color.LightGray, fontSize = 12.sp)
        Spacer(Modifier.height(12.dp))
        if (notifications.isEmpty()) {
            Surface(color = Panel, shape = RoundedCornerShape(14.dp), modifier = Modifier.fillMaxWidth()) {
                Text("You're all caught up. New match activity will appear here.", color = SoftWhite, modifier = Modifier.padding(18.dp))
            }
        } else {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                items(notifications, key = { it.id }) { item ->
                    Surface(color = Panel, shape = RoundedCornerShape(12.dp), modifier = Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(14.dp)) {
                            Text(item.title, color = SoftWhite, fontWeight = FontWeight.SemiBold)
                            Text(item.body, color = Color.LightGray, fontSize = 13.sp)
                            Text(java.text.SimpleDateFormat("dd MMM, hh:mm a", java.util.Locale.getDefault()).format(java.util.Date(item.createdAt)),
                                color = ElectricBlue, fontSize = 11.sp)
                        }
                    }
                }
            }
        }
    }
}

'''
if 'private fun NotificationCenterScreen' not in s:
    s=s.replace(anchor,screen+anchor)
p.write_text(s)
print('Added persistent in-app notification center and activity feed.')
