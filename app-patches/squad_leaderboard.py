from pathlib import Path
import sys

root = Path(sys.argv[1])
screen = root / "app/src/main/java/com/bttscore/app/PlayerProfilesScreen.kt"
s = screen.read_text(encoding="utf-8")

anchor = '''        if (players.isEmpty()) {
            item { Text("No players found. Add players to the squad first.", color = white) }
        }
        items(players.sortedBy { it.number.toIntOrNull() ?: Int.MAX_VALUE }, key = { it.id }) { player ->'''
insert = '''        if (players.isNotEmpty()) {
            item {
                val ranked = players.map { player ->
                    val playerEvents = events.filter { it.playerName.equals(player.name, true) }
                    val goals = playerEvents.count { it.eventType.equals("Goal", true) || it.eventType.equals("Penalty Goal", true) }
                    val assists = playerEvents.count { it.eventType.equals("Assist", true) }
                    val eventMatchIds = playerEvents.map { it.matchId }.toSet()
                    val lineupMatchIds = matches.filter { player.id in it.startingXI || player.id in it.substitutes }
                        .map { it.id }.toSet()
                    val appearances = (eventMatchIds + lineupMatchIds).size
                    Triple(player, goals, assists to appearances)
                }.sortedWith(compareByDescending<Triple<Player, Int, Pair<Int, Int>>> { it.second }
                    .thenByDescending { it.third.first }.thenByDescending { it.third.second }.thenBy { it.first.name })
                    .take(10)
                Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(16.dp)) {
                    Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                        Text("SQUAD LEADERBOARD", color = blue, style = MaterialTheme.typography.labelLarge)
                        Text("Top performers • goals, assists and match appearances", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                        ranked.forEachIndexed { index, row ->
                            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                                Text("#${index + 1}", color = if (index < 3) Color(0xFFFFC857) else Color(0xFF9FB4C9),
                                    style = MaterialTheme.typography.titleMedium, modifier = Modifier.width(34.dp))
                                Column(Modifier.weight(1f)) {
                                    Text(row.first.name, color = white, style = MaterialTheme.typography.titleSmall)
                                    Text("#${row.first.number} • ${row.first.position}", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                                }
                                Column(horizontalAlignment = Alignment.End) {
                                    Text("${row.second} G  •  ${row.third.first} A", color = blue, style = MaterialTheme.typography.labelLarge)
                                    Text("${row.third.second} apps", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                                }
                            }
                            if (index != ranked.lastIndex) HorizontalDivider(color = Color(0xFF263548))
                        }
                    }
                }
            }
        }
        if (players.isEmpty()) {
            item { Text("No players found. Add players to the squad first.", color = white) }
        }
        items(players.sortedBy { it.number.toIntOrNull() ?: Int.MAX_VALUE }, key = { it.id }) { player ->'''
if anchor not in s:
    if "SQUAD LEADERBOARD" in s:
        print("Squad leaderboard already present.")
        raise SystemExit(0)
    raise SystemExit("Could not locate Player Centre insertion point.")
s = s.replace(anchor, insert, 1)
screen.write_text(s, encoding="utf-8")
print("Squad leaderboard added to Player Centre.")
