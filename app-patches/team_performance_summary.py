from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/bttscore/app/PlayerProfilesScreen.kt"
s = screen.read_text(encoding="utf-8")
anchor = '''        if (players.isNotEmpty()) {
            item {
                val ranked = players.map { player ->'''
insert = '''        if (matches.isNotEmpty()) {
            item {
                val completed = matches.filter { it.status.equals("Completed", true) }
                val scored = completed.map { match ->
                    val matchRows = events.filter { it.matchId == match.id }
                    val forGoals = matchRows.count { it.eventType.equals("Goal", true) || it.eventType.equals("Penalty Goal", true) }
                    val againstGoals = matchRows.count { it.eventType.equals("Opponent Goal", true) || it.eventType.equals("Own Goal", true) }
                    Triple(match, forGoals, againstGoals)
                }
                val wins = scored.count { it.second > it.third }
                val draws = scored.count { it.second == it.third }
                val losses = scored.count { it.second < it.third }
                val goalsFor = scored.sumOf { it.second }
                val goalsAgainst = scored.sumOf { it.third }
                val recent = scored.sortedByDescending { it.first.id }.take(5).reversed()
                Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(16.dp)) {
                    Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text("TEAM PERFORMANCE", color = blue, style = MaterialTheme.typography.labelLarge)
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            ProfileStat("WINS", wins.toString(), Modifier.weight(1f))
                            ProfileStat("DRAWS", draws.toString(), Modifier.weight(1f))
                            ProfileStat("LOSSES", losses.toString(), Modifier.weight(1f))
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            ProfileStat("GOALS FOR", goalsFor.toString(), Modifier.weight(1f))
                            ProfileStat("GOALS AGAINST", goalsAgainst.toString(), Modifier.weight(1f))
                            ProfileStat("DIFFERENCE", (goalsFor - goalsAgainst).toString(), Modifier.weight(1f))
                        }
                        Text("RECENT FORM", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.labelSmall)
                        if (recent.isEmpty()) {
                            Text("Complete matches to see team form.", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                        } else {
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                                recent.forEach { result ->
                                    val outcome = when {
                                        result.second > result.third -> "W"
                                        result.second < result.third -> "L"
                                        else -> "D"
                                    }
                                    val tint = when (outcome) {
                                        "W" -> Color(0xFF36C98F)
                                        "L" -> Color(0xFFFF7373)
                                        else -> Color(0xFFFFC857)
                                    }
                                    Column(Modifier.weight(1f).background(tint.copy(alpha = 0.14f), RoundedCornerShape(9.dp)).padding(vertical = 8.dp),
                                        horizontalAlignment = Alignment.CenterHorizontally) {
                                        Text(outcome, color = tint, style = MaterialTheme.typography.titleMedium)
                                        Text("${result.second}-${result.third}", color = white, style = MaterialTheme.typography.labelSmall)
                                    }
                                }
                            }
                        }
                        Text("${completed.size} completed matches • ${matches.count { it.status.equals("Live", true) }} live",
                            color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
        if (players.isNotEmpty()) {
            item {
                val ranked = players.map { player ->'''
if anchor not in s:
    if "TEAM PERFORMANCE" in s:
        print("Team performance summary already present.")
        raise SystemExit(0)
    raise SystemExit("Could not locate squad leaderboard insertion point.")
s = s.replace(anchor, insert, 1)
screen.write_text(s, encoding="utf-8")
print("Team performance summary and recent form added.")
