from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/bttscore/app/PlayerProfilesScreen.kt"
s = screen.read_text(encoding="utf-8")

anchor = '''        if (players.isNotEmpty()) {
            item {
                val ranked = players.map { player ->'''
insert = '''        val completedForH2H = matches.filter { it.status.equals("Completed", true) && it.opponent.isNotBlank() }
        val opponentGroups = completedForH2H.groupBy { it.opponent.trim() }
            .map { (opponent, opponentMatches) ->
                val results = opponentMatches.map { match ->
                    val rows = events.filter { it.matchId == match.id }
                    val gf = rows.count { it.eventType.equals("Goal", true) || it.eventType.equals("Penalty Goal", true) }
                    val ga = rows.count { it.eventType.equals("Opponent Goal", true) || it.eventType.equals("Own Goal", true) }
                    Triple(match, gf, ga)
                }
                val wins = results.count { it.second > it.third }
                val draws = results.count { it.second == it.third }
                val losses = results.count { it.second < it.third }
                opponent to listOf(results.size, wins, draws, losses, results.sumOf { it.second }, results.sumOf { it.third })
            }
            .sortedWith(compareByDescending<Pair<String, List<Int>>> { it.second[0] }.thenBy { it.first.lowercase() })
            .take(5)
        if (opponentGroups.isNotEmpty()) {
            item {
                Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(16.dp)) {
                    Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text("OPPONENT HEAD-TO-HEAD", color = blue, style = MaterialTheme.typography.labelLarge)
                        Text("Your team's record against each opponent", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                        opponentGroups.forEachIndexed { index, entry ->
                            val stats = entry.second
                            Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                                Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                                    Text(entry.first, color = white, style = MaterialTheme.typography.titleSmall, modifier = Modifier.weight(1f))
                                    Text("${stats[0]} played", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                                }
                                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                                    ProfileStat("W", stats[1].toString(), Modifier.weight(1f))
                                    ProfileStat("D", stats[2].toString(), Modifier.weight(1f))
                                    ProfileStat("L", stats[3].toString(), Modifier.weight(1f))
                                    ProfileStat("GF", stats[4].toString(), Modifier.weight(1f))
                                    ProfileStat("GA", stats[5].toString(), Modifier.weight(1f))
                                }
                            }
                            if (index != opponentGroups.lastIndex) HorizontalDivider(color = Color(0xFF263548))
                        }
                    }
                }
            }
        }
        if (players.isNotEmpty()) {
            item {
                val ranked = players.map { player ->'''
if anchor not in s:
    if "OPPONENT HEAD-TO-HEAD" in s:
        print("Opponent head-to-head already present.")
        raise SystemExit(0)
    raise SystemExit("Could not locate squad leaderboard insertion point.")
s = s.replace(anchor, insert, 1)
screen.write_text(s, encoding="utf-8")
print("Opponent head-to-head records added.")
