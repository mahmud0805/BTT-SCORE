from pathlib import Path
import sys

p = Path(sys.argv[1]) / "app/src/main/java/com/bttscore/app/PlayerProfilesScreen.kt"
s = p.read_text(encoding="utf-8")

if "PLAYER COMPARISON" in s:
    print("Player comparison already present.")
    raise SystemExit(0)

anchor = '''    var selectedId by remember { mutableStateOf<Long?>(null) }
'''
replacement = '''    var selectedId by remember { mutableStateOf<Long?>(null) }
    var compareFirstId by remember(players) { mutableStateOf(players.getOrNull(0)?.id) }
    var compareSecondId by remember(players) { mutableStateOf(players.getOrNull(1)?.id ?: players.getOrNull(0)?.id) }
    var compareFirstMenu by remember { mutableStateOf(false) }
    var compareSecondMenu by remember { mutableStateOf(false) }
'''
if anchor not in s:
    raise SystemExit("comparison state anchor missing")
s = s.replace(anchor, replacement, 1)

anchor = '''        selected?.let { player ->
'''
comparison_ui = '''        item {
            val firstPlayer = players.firstOrNull { it.id == compareFirstId }
            val secondPlayer = players.firstOrNull { it.id == compareSecondId }
            val firstStats = firstPlayer?.let { calculatePlayerComparisonStats(it, matches, events) }
            val secondStats = secondPlayer?.let { calculatePlayerComparisonStats(it, matches, events) }
            Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(18.dp)) {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text("PLAYER COMPARISON", color = blue, style = MaterialTheme.typography.labelLarge)
                    Text("Compare career performance side by side.", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Box(Modifier.weight(1f)) {
                            OutlinedButton(onClick = { compareFirstMenu = true }, modifier = Modifier.fillMaxWidth()) {
                                Text(firstPlayer?.name ?: "Select player", maxLines = 1)
                            }
                            DropdownMenu(expanded = compareFirstMenu, onDismissRequest = { compareFirstMenu = false }) {
                                players.forEach { candidate ->
                                    DropdownMenuItem(text = { Text(candidate.name) }, onClick = {
                                        compareFirstId = candidate.id
                                        compareFirstMenu = false
                                    })
                                }
                            }
                        }
                        Box(Modifier.weight(1f)) {
                            OutlinedButton(onClick = { compareSecondMenu = true }, modifier = Modifier.fillMaxWidth()) {
                                Text(secondPlayer?.name ?: "Select player", maxLines = 1)
                            }
                            DropdownMenu(expanded = compareSecondMenu, onDismissRequest = { compareSecondMenu = false }) {
                                players.forEach { candidate ->
                                    DropdownMenuItem(text = { Text(candidate.name) }, onClick = {
                                        compareSecondId = candidate.id
                                        compareSecondMenu = false
                                    })
                                }
                            }
                        }
                    }
                    if (firstStats != null && secondStats != null) {
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                            Text(firstPlayer?.position.orEmpty(), color = Color(0xFF9FB4C9), style = MaterialTheme.typography.labelSmall)
                            Text(secondPlayer?.position.orEmpty(), color = Color(0xFF9FB4C9), style = MaterialTheme.typography.labelSmall)
                        }
                        HorizontalDivider(color = Color(0xFF263548))
                        PlayerComparisonMetric("Appearances", firstStats.appearances, secondStats.appearances)
                        PlayerComparisonMetric("Goals", firstStats.goals, secondStats.goals)
                        PlayerComparisonMetric("Assists", firstStats.assists, secondStats.assists)
                        PlayerComparisonMetric("Clean sheets", firstStats.cleanSheets, secondStats.cleanSheets)
                        PlayerComparisonMetric("Saves", firstStats.saves, secondStats.saves)
                        PlayerComparisonMetric("Tackles", firstStats.tackles, secondStats.tackles)
                        PlayerComparisonMetric("Key passes", firstStats.keyPasses, secondStats.keyPasses)
                        PlayerComparisonMetric("Interceptions", firstStats.interceptions, secondStats.interceptions)
                        PlayerComparisonMetric("Blocks", firstStats.blocks, secondStats.blocks)
                        PlayerComparisonMetric("Clearances", firstStats.clearances, secondStats.clearances)
                        PlayerComparisonMetric("Shots", firstStats.shots, secondStats.shots)
                        PlayerComparisonMetric("Successful dribbles", firstStats.dribbles, secondStats.dribbles)
                        PlayerComparisonMetric("Yellow cards", firstStats.yellowCards, secondStats.yellowCards)
                        PlayerComparisonMetric("Red cards", firstStats.redCards, secondStats.redCards)
                    } else {
                        Text("Add squad players to compare their recorded statistics.", color = Color(0xFFB7C8D9))
                    }
                }
            }
        }
        selected?.let { player ->
'''
if anchor not in s:
    raise SystemExit("comparison UI insertion anchor missing")
s = s.replace(anchor, comparison_ui, 1)

helper = '''
private data class PlayerComparisonStats(
    val appearances: Int,
    val goals: Int,
    val assists: Int,
    val cleanSheets: Int,
    val saves: Int,
    val tackles: Int,
    val keyPasses: Int,
    val interceptions: Int,
    val blocks: Int,
    val clearances: Int,
    val shots: Int,
    val dribbles: Int,
    val yellowCards: Int,
    val redCards: Int
)

private fun calculatePlayerComparisonStats(
    player: Player,
    matches: List<MatchRecord>,
    events: List<MatchEvent>
): PlayerComparisonStats {
    val rows = events.filter { it.playerName.equals(player.name, true) }
    val appearanceIds = rows.map { it.matchId }.toSet() +
        matches.filter { player.id in it.startingXI || player.id in it.substitutes }.map { it.id }.toSet()
    val cleanSheets = if (player.position.contains("Goalkeeper", true) || player.position.contains("Defender", true)) {
        matches.count { match ->
            match.id in appearanceIds && match.status.equals("Completed", true) &&
                events.none { it.matchId == match.id && (it.eventType.equals("Opponent Goal", true) || it.eventType.equals("Own Goal", true)) }
        }
    } else 0
    return PlayerComparisonStats(
        appearances = appearanceIds.size,
        goals = rows.count { it.eventType.equals("Goal", true) || it.eventType.equals("Penalty Goal", true) },
        assists = rows.count { it.eventType.equals("Assist", true) },
        cleanSheets = cleanSheets,
        saves = rows.count { it.eventType.equals("Save", true) || it.eventType.equals("Super Save", true) },
        tackles = rows.count { it.eventType.equals("Tackle", true) },
        keyPasses = rows.count { it.eventType.equals("Key Pass", true) },
        interceptions = rows.count { it.eventType.equals("Interception", true) },
        blocks = rows.count { it.eventType.equals("Block", true) },
        clearances = rows.count { it.eventType.equals("Clearance", true) },
        shots = rows.count { it.eventType.equals("Shot", true) },
        dribbles = rows.count { it.eventType.equals("Successful Dribble", true) },
        yellowCards = rows.count { it.eventType.equals("Yellow Card", true) },
        redCards = rows.count { it.eventType.equals("Red Card", true) }
    )
}

@Composable
private fun PlayerComparisonMetric(label: String, first: Int, second: Int) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        Text(first.toString(), modifier = Modifier.weight(1f), color = Color(0xFFF4F7FB), style = MaterialTheme.typography.titleMedium)
        Text(label, modifier = Modifier.weight(2f), color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall, textAlign = androidx.compose.ui.text.style.TextAlign.Center)
        Text(second.toString(), modifier = Modifier.weight(1f), color = Color(0xFFF4F7FB), style = MaterialTheme.typography.titleMedium, textAlign = androidx.compose.ui.text.style.TextAlign.End)
    }
}

'''
s += helper
p.write_text(s, encoding="utf-8")
print("Player comparison UI and 14 career metrics added.")
