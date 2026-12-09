from pathlib import Path
import sys
p=Path(sys.argv[1])/"app/src/main/java/com/bttscore/app/TournamentScreen.kt"
s=p.read_text(encoding="utf-8")
old='''        val isLeague = tournament["format"]?.toString() == "LEAGUE" || tournament["format"]?.toString() == "GROUP_KNOCKOUT"
        val standings = buildStandings(participants, fixtures)
        AlertDialog('''
new='''        val isLeague = tournament["format"]?.toString() == "LEAGUE"
        val isGroupCup = tournament["format"]?.toString() == "GROUP_KNOCKOUT"
        val standings = buildStandings(participants, fixtures)
        AlertDialog('''
if old not in s: raise SystemExit("standings declaration anchor missing")
s=s.replace(old,new,1)
old='''                    if (isLeague) {
                        Text("TABLE", style = MaterialTheme.typography.titleSmall)
                        standings.forEachIndexed { index, row ->
                            Text((index + 1).toString() + ". " + row.name + "  P" + row.played + "  GD " + row.gd + "  Pts " + row.points)
                        }
                    } else Text(if (tournament["format"]?.toString() == "GROUP_KNOCKOUT") "GROUP STAGE TABLE" else "KNOCKOUT BRACKET", style = MaterialTheme.typography.titleSmall)'''
new='''                    if (isLeague) {
                        Text("LEAGUE TABLE", style = MaterialTheme.typography.titleSmall)
                        standings.forEachIndexed { index, row -> Text(standingLine(index, row)) }
                    } else if (isGroupCup) {
                        val groups = participants.groupBy { it["group"]?.toString() ?: "Group A" }.toSortedMap()
                        groups.forEach { (groupName, members) ->
                            Text(groupName.uppercase(), style = MaterialTheme.typography.titleSmall)
                            buildStandings(members, fixtures.filter { it["group"]?.toString() == groupName }).forEachIndexed { index, row ->
                                Text(standingLine(index, row))
                            }
                        }
                        Text("KNOCKOUT BRACKET", style = MaterialTheme.typography.titleSmall)
                    } else Text("KNOCKOUT BRACKET", style = MaterialTheme.typography.titleSmall)'''
if old not in s: raise SystemExit("table UI anchor missing")
s=s.replace(old,new,1)
old='''                            Text((fixture["round"]?.toString() ?: "Round 1") + " • " + home + "  " + score + "  " + away)'''
new='''                            Text((fixture["group"]?.toString()?.let { it + " • " } ?: "") + (fixture["round"]?.toString() ?: "Round 1") + " • " + home + "  " + score + "  " + away)'''
if old not in s: raise SystemExit("fixture title anchor missing")
s=s.replace(old,new,1)
old='''                        val updated = fixtures.map { row ->
                            if (row["fixtureId"] == fixture["fixtureId"]) row + mapOf(
                                "homeScore" to (homeScore.toIntOrNull() ?: 0),
                                "awayScore" to (awayScore.toIntOrNull() ?: 0),
                                "status" to "PLAYED"
                            ) else row
                        }
                        busy = true
                        firebase.updateTournamentFixtures(tournamentId, updated, {
                            busy = false; resultFixture = null
                            selectedTournament = tournament + mapOf("fixtures" to updated)
                            status = "Result saved."
                        }, { busy = false; status = it })'''
new='''                        val updated = fixtures.map { row ->
                            if (row["fixtureId"] == fixture["fixtureId"]) row + mapOf(
                                "homeScore" to (homeScore.toIntOrNull() ?: 0),
                                "awayScore" to (awayScore.toIntOrNull() ?: 0),
                                "status" to "PLAYED"
                            ) else row
                        }
                        var finalFixtures = updated
                        var progressionMessage = "Result saved."
                        if (isGroupCup) {
                            val groupFixtures = updated.filter { it["group"] != null }
                            val knockoutFixtures = updated.filter { it["stage"]?.toString() == "KNOCKOUT" }
                            if (knockoutFixtures.isEmpty() && groupFixtures.isNotEmpty() && groupFixtures.all { it["status"] == "PLAYED" }) {
                                val groups = participants.groupBy { it["group"]?.toString() ?: "Group A" }.toSortedMap()
                                val qualifiers = groups.mapValues { (groupName, members) ->
                                    buildStandings(members, groupFixtures.filter { it["group"]?.toString() == groupName }).take(2)
                                }
                                if (qualifiers.values.all { it.size == 2 }) {
                                    val opening = makeOpeningKnockoutFixtures(qualifiers)
                                    finalFixtures = updated + opening
                                    progressionMessage = "Group stage complete — qualified teams advanced to " + (opening.firstOrNull()?.get("round") ?: "knockout") + "."
                                }
                            } else if (knockoutFixtures.isNotEmpty()) {
                                val latestRound = knockoutFixtures.mapNotNull { it["round"]?.toString() }.distinct().lastOrNull()
                                val roundFixtures = knockoutFixtures.filter { it["round"]?.toString() == latestRound }
                                if (roundFixtures.isNotEmpty() && roundFixtures.all { it["status"] == "PLAYED" }) {
                                    val tied = roundFixtures.any { (it["homeScore"] as? Number)?.toInt() == (it["awayScore"] as? Number)?.toInt() }
                                    if (!tied) {
                                        val winners = roundFixtures.map { row ->
                                            val homeWon = (row["homeScore"] as Number).toInt() > (row["awayScore"] as Number).toInt()
                                            if (homeWon) mapOf("teamId" to row["homeTeamId"].toString(), "teamName" to row["homeTeamName"].toString())
                                            else mapOf("teamId" to row["awayTeamId"].toString(), "teamName" to row["awayTeamName"].toString())
                                        }
                                        if (winners.size > 1) {
                                            val nextRound = when (winners.size) { 4 -> "Semi-final"; 2 -> "Final"; else -> "Next Round" }
                                            val next = makeNextKnockoutRound(winners, nextRound, knockoutFixtures.size)
                                            finalFixtures = updated + next
                                            progressionMessage = "Winners advanced automatically to " + nextRound + "."
                                        } else progressionMessage = "Tournament champion: " + winners.first()["teamName"] + "!"
                                    } else progressionMessage = "Knockout round has a draw. Set a decisive score before the next round can be generated."
                                }
                            }
                        }
                        busy = true
                        firebase.updateTournamentFixtures(tournamentId, finalFixtures, {
                            busy = false; resultFixture = null
                            selectedTournament = tournament + mapOf("fixtures" to finalFixtures)
                            status = progressionMessage
                        }, { busy = false; status = it })'''
if old not in s: raise SystemExit("result save block anchor missing")
s=s.replace(old,new,1)
helpers=r'''
private fun standingLine(index: Int, row: TournamentStanding): String =
    (index + 1).toString() + ". " + row.name + "  P" + row.played + " W" + row.won +
        " D" + row.drawn + " L" + row.lost + " GF" + row.gf + " GA" + row.ga +
        " GD" + row.gd + " Pts " + row.points

private fun makeOpeningKnockoutFixtures(groups: Map<String, List<TournamentStanding>>): List<Map<String, Any>> {
    val names = groups.keys.toList()
    val pairings = mutableListOf<Pair<TournamentStanding, TournamentStanding>>()
    if (names.size == 1) {
        val table = groups[names.first()].orEmpty()
        if (table.size >= 2) pairings.add(table[0] to table[1])
    } else {
        for (i in names.indices step 2) {
            if (i + 1 < names.size) {
                val first = groups[names[i]].orEmpty()
                val second = groups[names[i + 1]].orEmpty()
                if (first.size >= 2 && second.size >= 2) {
                    pairings.add(first[0] to second[1])
                    pairings.add(second[0] to first[1])
                }
            }
        }
    }
    val label = when (pairings.size) { 1 -> "Final"; 2 -> "Semi-final"; 4 -> "Quarter-final"; else -> "Knockout" }
    return pairings.mapIndexed { index, pair ->
        mapOf(
            "fixtureId" to "KO_1_$index", "stage" to "KNOCKOUT", "round" to label,
            "homeTeamId" to pair.first.teamId, "homeTeamName" to pair.first.name,
            "awayTeamId" to pair.second.teamId, "awayTeamName" to pair.second.name,
            "status" to "SCHEDULED"
        )
    }
}

private fun makeNextKnockoutRound(
    teams: List<Map<String, Any>>, round: String, offset: Int
): List<Map<String, Any>> = teams.chunked(2).mapIndexedNotNull { index, pair ->
    if (pair.size < 2) null else mapOf(
        "fixtureId" to "KO_\${offset}_$index", "stage" to "KNOCKOUT", "round" to round,
        "homeTeamId" to pair[0]["teamId"].toString(), "homeTeamName" to pair[0]["teamName"].toString(),
        "awayTeamId" to pair[1]["teamId"].toString(), "awayTeamName" to pair[1]["teamName"].toString(),
        "status" to "SCHEDULED"
    )
}
'''
anchor='private fun makeLeagueFixtures(teams: List<Map<String, Any>>): List<Map<String, Any>> {'
if 'private fun standingLine(' not in s:
    if anchor not in s: raise SystemExit("helper insertion anchor missing")
    s=s.replace(anchor,helpers+"\n"+anchor,1)
p.write_text(s,encoding="utf-8")
print("Group tables and automatic knockout progression applied.")
