from pathlib import Path
import sys
p=Path(sys.argv[1])/"app/src/main/java/com/bttscore/app/TournamentScreen.kt"
s=p.read_text(encoding="utf-8")
def rep(old,new,label):
    global s
    if old not in s: raise SystemExit(label+" anchor missing")
    s=s.replace(old,new,1)
rep('''    var awayScore by remember { mutableStateOf("0") }
''','''    var awayScore by remember { mutableStateOf("0") }
    var homeScorers by remember { mutableStateOf("") }
    var awayScorers by remember { mutableStateOf("") }
    var homeAssists by remember { mutableStateOf("") }
    var awayAssists by remember { mutableStateOf("") }
''',"score state")
rep('''                    HorizontalDivider()
                    Text("FIXTURES", style = MaterialTheme.typography.titleSmall)''','''                    val scorerRows = tournamentPlayerLeaderboard(fixtures, "Scorers")
                    val assistRows = tournamentPlayerLeaderboard(fixtures, "Assists")
                    HorizontalDivider()
                    Text("TOURNAMENT TOP SCORERS", style = MaterialTheme.typography.titleSmall)
                    if (scorerRows.isEmpty()) Text("No scorers recorded yet.")
                    scorerRows.take(10).forEachIndexed { index, row -> Text("\${index + 1}. \${row.first}  •  \${row.second} goals") }
                    Text("TOP ASSISTS", style = MaterialTheme.typography.titleSmall)
                    if (assistRows.isEmpty()) Text("No assists recorded yet.")
                    assistRows.take(10).forEachIndexed { index, row -> Text("\${index + 1}. \${row.first}  •  \${row.second} assists") }
                    HorizontalDivider()
                    Text("FIXTURES", style = MaterialTheme.typography.titleSmall)''',"leaderboard UI")
rep('''                                awayScore = (fixture["awayScore"]?.toString() ?: "0")
''','''                                awayScore = (fixture["awayScore"]?.toString() ?: "0")
                                homeScorers = fixture["homeScorers"]?.toString() ?: ""
                                awayScorers = fixture["awayScorers"]?.toString() ?: ""
                                homeAssists = fixture["homeAssists"]?.toString() ?: ""
                                awayAssists = fixture["awayAssists"]?.toString() ?: ""
''',"load player stats")
rep('''                        OutlinedTextField(awayScore, { awayScore = it.filter(Char::isDigit).take(2) }, label = { Text("Away goals") })
''','''                        OutlinedTextField(awayScore, { awayScore = it.filter(Char::isDigit).take(2) }, label = { Text("Away goals") })
                        Text("Enter player names separated by commas; use one name per goal/assist.")
                        OutlinedTextField(homeScorers, { homeScorers = it }, label = { Text("Home goal scorers") }, modifier = Modifier.fillMaxWidth())
                        OutlinedTextField(awayScorers, { awayScorers = it }, label = { Text("Away goal scorers") }, modifier = Modifier.fillMaxWidth())
                        OutlinedTextField(homeAssists, { homeAssists = it }, label = { Text("Home assists") }, modifier = Modifier.fillMaxWidth())
                        OutlinedTextField(awayAssists, { awayAssists = it }, label = { Text("Away assists") }, modifier = Modifier.fillMaxWidth())
''',"scorer input UI")
rep('''                                "awayScore" to (awayScore.toIntOrNull() ?: 0),
                                "status" to "PLAYED"
''','''                                "awayScore" to (awayScore.toIntOrNull() ?: 0),
                                "homeScorers" to homeScorers,
                                "awayScorers" to awayScorers,
                                "homeAssists" to homeAssists,
                                "awayAssists" to awayAssists,
                                "status" to "PLAYED"
''',"save player stats")
helper = '''
private fun tournamentPlayerLeaderboard(
    fixtures: List<Map<String, Any>>, category: String
): List<Pair<String, Int>> {
    val fieldNames = when (category) {
        "Scorers" -> listOf("homeScorers", "awayScorers")
        else -> listOf("homeAssists", "awayAssists")
    }
    val totals = linkedMapOf<String, Int>()
    fixtures.filter { it["status"] == "PLAYED" }.forEach { fixture ->
        fieldNames.forEach { field ->
            fixture[field]?.toString().orEmpty().split(",").map { it.trim() }
                .filter { it.isNotBlank() }.forEach { name ->
                    totals[name] = (totals[name] ?: 0) + 1
                }
        }
    }
    return totals.entries.map { it.key to it.value }
        .sortedWith(compareByDescending<Pair<String, Int>> { it.second }.thenBy { it.first.lowercase() })
}

'''
if 'private fun tournamentPlayerLeaderboard(' not in s:
    anchor='private fun standingLine('
    if anchor not in s: raise SystemExit("leaderboard helper insertion anchor missing")
    s=s.replace(anchor,helper+anchor,1)
p.write_text(s,encoding="utf-8")
print("Tournament scorer and assist leaderboards patched.")
