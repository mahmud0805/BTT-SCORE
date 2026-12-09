import sys
from pathlib import Path
root = Path(sys.argv[1])
p = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = p.read_text(encoding="utf-8")
s = s.replace('listOf("Home", "Notifications", "Account", "Team Hub",', 'listOf("Home", "Notifications", "Account", "Football News", "Team Hub",', 1)
s = s.replace('''    LaunchedEffect(matches) {
        MatchReminderScheduler.sync(context, matches)
    }''','''    LaunchedEffect(matches) {
        MatchReminderScheduler.sync(context, matches)
    }
    LaunchedEffect(selectedTab) {
        if (selectedTab == "Notifications") notifications = loadBttNotifications(context)
    }''',1)

s = s.replace('''                "Account" -> PlayerAccountScreen(firebase, context, Modifier.padding(padding))
                "Matches"''','''                "Account" -> PlayerAccountScreen(firebase, context, Modifier.padding(padding))
                "Football News" -> FootballNewsScreen(Modifier.padding(padding))
                "Matches"''',1)
if "private fun FootballNewsScreen(" not in s:
    marker = "@Composable\nprivate fun PlayerAccountScreen("
    news = r'''private data class FootballNewsItem(
    val title: String, val summary: String, val link: String, val published: String
)

private fun fetchFootballNews(onDone: (List<FootballNewsItem>) -> Unit, onError: (String) -> Unit) {
    Thread {
        var connection: java.net.HttpURLConnection? = null
        try {
            connection = (java.net.URL("https://feeds.bbci.co.uk/sport/football/rss.xml").openConnection() as java.net.HttpURLConnection).apply {
                connectTimeout = 15000
                readTimeout = 20000
                setRequestProperty("User-Agent", "BTT-SCORE-Android/1.0")
                setRequestProperty("Accept", "application/rss+xml, application/xml, text/xml")
            }
            if (connection.responseCode !in 200..299) throw IllegalStateException("BBC Sport news feed is unavailable (${connection.responseCode}).")
            val parser = android.util.Xml.newPullParser()
            val xml = connection.inputStream.bufferedReader().use { it.readText() }
            parser.setInput(java.io.StringReader(xml))
            val results = mutableListOf<FootballNewsItem>()
            var event = parser.eventType
            var inItem = false
            var title = ""
            var summary = ""
            var link = ""
            var published = ""
            while (event != org.xmlpull.v1.XmlPullParser.END_DOCUMENT && results.size < 30) {
                if (event == org.xmlpull.v1.XmlPullParser.START_TAG) {
                    when (parser.name.lowercase()) {
                        "item" -> { inItem = true; title = ""; summary = ""; link = ""; published = "" }
                        "title" -> if (inItem) title = parser.nextText().trim()
                        "description" -> if (inItem) summary = parser.nextText().trim()
                        "link" -> if (inItem) link = parser.nextText().trim()
                        "pubdate" -> if (inItem) published = parser.nextText().trim()
                    }
                } else if (event == org.xmlpull.v1.XmlPullParser.END_TAG && parser.name.equals("item", true)) {
                    if (title.isNotBlank() && link.startsWith("https://")) {
                        val clean = android.text.Html.fromHtml(summary, android.text.Html.FROM_HTML_MODE_COMPACT).toString()
                            .replace(Regex("\\s+"), " ").trim().take(260)
                        results.add(FootballNewsItem(title, clean, link, published))
                    }
                    inItem = false
                }
                event = parser.next()
            }
            if (results.isEmpty()) throw IllegalStateException("No news articles were returned. Try again later.")
            android.os.Handler(android.os.Looper.getMainLooper()).post { onDone(results) }
        } catch (e: Exception) {
            android.os.Handler(android.os.Looper.getMainLooper()).post { onError(e.localizedMessage ?: "Could not load football news.") }
        } finally { connection?.disconnect() }
    }.start()
}

@Composable
private fun FootballNewsScreen(modifier: Modifier = Modifier) {
    var news by remember { mutableStateOf<List<FootballNewsItem>>(emptyList()) }
    var loading by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf("") }
    val context = LocalContext.current
    fun refresh() {
        loading = true
        error = ""
        fetchFootballNews(
            onDone = { news = it; loading = false },
            onError = { error = it; loading = false }
        )
    }
    LaunchedEffect(Unit) { refresh() }
    Column(modifier.fillMaxSize().background(Ink).padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text("FOOTBALL NEWS", color = Color(0xFF62BCFF), fontSize = 11.sp, fontWeight = FontWeight.ExtraBold)
                Text("Latest stories", color = SoftWhite, fontSize = 25.sp, fontWeight = FontWeight.Black)
            }
            OutlinedButton(onClick = { refresh() }, enabled = !loading) { Text(if (loading) "Loading…" else "Refresh") }
        }
        Text("Source: BBC Sport Football • Open any story to read the full article.", color = Color(0xFF9FB4C9), fontSize = 11.sp)
        if (loading && news.isEmpty()) {
            CircularProgressIndicator()
            Text("Loading latest football headlines…", color = SoftWhite)
        }
        if (error.isNotBlank()) {
            Surface(color = Panel, shape = RoundedCornerShape(12.dp), modifier = Modifier.fillMaxWidth()) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(error, color = Color(0xFFFFC857), fontSize = 12.sp)
                    TextButton(onClick = { refresh() }, enabled = !loading) { Text("Try again") }
                }
            }
        }
        if (news.isNotEmpty()) {
            LazyColumn(verticalArrangement = Arrangement.spacedBy(9.dp)) {
                items(news) { item ->
                    Card(
                        onClick = {
                            try { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(item.link))) }
                            catch (_: Exception) { error = "Could not open this article link." }
                        },
                        colors = CardDefaults.cardColors(containerColor = Panel),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                            Text(item.title, color = SoftWhite, fontWeight = FontWeight.Bold, fontSize = 15.sp)
                            if (item.summary.isNotBlank()) Text(item.summary, color = Color(0xFFB7C8D9), fontSize = 12.sp)
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                                Text(item.published, color = ElectricBlue, fontSize = 10.sp)
                                Text("BBC SPORT ↗", color = Color(0xFF62BCFF), fontSize = 10.sp, fontWeight = FontWeight.Bold)
                            }
                        }
                    }
                }
            }
        }
        Text("Headlines and short summaries are attributed to BBC Sport. Article content remains on the publisher's website.", color = Color(0xFF8299B0), fontSize = 10.sp)
    }
}

'''
    if marker not in s: raise SystemExit("PlayerAccountScreen marker missing")
    s = s.replace(marker, news + marker, 1)
p.write_text(s, encoding="utf-8")
print("BBC Sport football RSS news screen added.")
