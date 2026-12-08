from pathlib import Path
import sys

root = Path(sys.argv[1])
source = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = source.read_text()
old_nav = 'listOf("Home", "Matches", "Squad", "Report", "Contact", "Settings")'
new_nav = 'listOf("Home", "Matches", "Progress", "Squad", "Report", "Contact", "Settings")'
if old_nav in s:
    s = s.replace(old_nav, new_nav, 1)
elif new_nav not in s:
    raise SystemExit("Could not locate bottom navigation")
route = '                "Progress" -> ProgressScreen(players, matches, matchEvents, Modifier.padding(padding))\n'
anchor = '                "Report" -> ReportScreen(firebase, cloudReady, Modifier.padding(padding))'
if '"Progress" -> ProgressScreen(' not in s:
    if anchor not in s: raise SystemExit("Could not locate Report route")
    s = s.replace(anchor, route + anchor, 1)
marker = "@Composable\nprivate fun HomeScreen("
if "private fun ProgressScreen(" not in s:
    screen = r'''@Composable
private fun ProgressScreen(players: List<Player>, matches: List<MatchRecord>, events: List<MatchEvent>, modifier: Modifier = Modifier) {
    val completed = matches.filter { it.status.equals("Completed", true) }
    val results = completed.map { match ->
        val rows = events.filter { it.matchId == match.id }
        Triple(match, rows.count { it.eventType == "Goal" }, rows.count { it.eventType == "Opponent Goal" })
    }
    val wins = results.count { it.second > it.third }
    val draws = results.count { it.second == it.third }
    val losses = results.count { it.second < it.third }
    val goalsFor = results.sumOf { it.second }
    val goalsAgainst = results.sumOf { it.third }
    val playerStats = players.map { player ->
        val rows = events.filter { it.playerName.equals(player.name, true) }
        Triple(player, rows.count { it.eventType == "Goal" }, rows.count { it.eventType == "Assist" })
    }.sortedWith(compareByDescending<Triple<Player, Int, Int>> { it.second }.thenByDescending { it.third })
    LazyColumn(modifier.fillMaxSize().background(Ink).padding(horizontal = 16.dp),
        contentPadding = PaddingValues(top = 20.dp, bottom = 28.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        item {
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("TEAM & PLAYER PROGRESS", color = Color(0xFF69C5FF), fontSize = 12.sp, fontWeight = FontWeight.ExtraBold)
                Text("Performance Centre", color = SoftWhite, fontSize = 25.sp, fontWeight = FontWeight.Black)
                Text("Calculated from recorded match events and completed results.", color = Color(0xFF9FB4C9), fontSize = 12.sp)
            }
        }
        item {
            Card(colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("TEAM RECORD", color = Color(0xFF70C8FF), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        StatTile("PLAYED", completed.size.toString(), Modifier.weight(1f))
                        StatTile("WINS", wins.toString(), Modifier.weight(1f))
                        StatTile("DRAWS", draws.toString(), Modifier.weight(1f))
                        StatTile("LOSSES", losses.toString(), Modifier.weight(1f))
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        StatTile("GOALS FOR", goalsFor.toString(), Modifier.weight(1f))
                        StatTile("AGAINST", goalsAgainst.toString(), Modifier.weight(1f))
                        StatTile("DIFFERENCE", (goalsFor-goalsAgainst).toString(), Modifier.weight(1f))
                    }
                }
            }
        }
        item {
            Card(colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("RECENT RESULTS", color = Color(0xFF70C8FF), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    if (results.isEmpty()) Text("No completed match results yet.", color = Color(0xFFB7C8D9), fontSize = 12.sp)
                    results.takeLast(8).reversed().forEach { (match, scored, conceded) ->
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text("vs ${match.opponent}", color = SoftWhite, fontWeight = FontWeight.SemiBold)
                                Text(match.date, color = Color(0xFF9FB4C9), fontSize = 10.sp)
                            }
                            Text("$scored - $conceded", color = SoftWhite, fontWeight = FontWeight.Bold)
                            val outcome = if (scored > conceded) "W" else if (scored == conceded) "D" else "L"
                            Text(outcome, color = if (outcome == "W") Color(0xFF55D69E) else if (outcome == "D") Color(0xFFFFC857) else Color(0xFFFF7777), fontWeight = FontWeight.Black)
                        }
                    }
                }
            }
        }
        item {
            Card(colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                    Text("PLAYER LEADERBOARD", color = Color(0xFF70C8FF), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    if (playerStats.isEmpty()) Text("Add players and record events to build statistics.", color = Color(0xFFB7C8D9), fontSize = 12.sp)
                    playerStats.take(20).forEachIndexed { index, stat ->
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                            Text("${index+1}.", color = Color(0xFF70C8FF), modifier = Modifier.width(25.dp), fontWeight = FontWeight.Bold)
                            Column(Modifier.weight(1f)) {
                                Text("${stat.first.name}  #${stat.first.number}", color = SoftWhite, fontWeight = FontWeight.SemiBold)
                                Text(stat.first.position, color = Color(0xFF9FB4C9), fontSize = 10.sp)
                            }
                            Text("${stat.second} G • ${stat.third} A", color = SoftWhite, fontWeight = FontWeight.Bold, fontSize = 12.sp)
                        }
                        if (index != playerStats.take(20).lastIndex) HorizontalDivider(color = Color(0xFF263548))
                    }
                }
            }
        }
        item {
            Text("XP, coins, awards, official ratings, appearances and season comparisons need separate verified records and are not calculated here yet.",
                color = Color(0xFF8FA4B9), fontSize = 10.sp, lineHeight = 15.sp)
        }
    }
}

'''
    if marker not in s: raise SystemExit("Could not locate HomeScreen")
    s = s.replace(marker, screen + marker, 1)
source.write_text(s)
print("Progress dashboard patch applied.")
