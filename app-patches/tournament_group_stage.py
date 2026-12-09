from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/"app/src/main/java/com/bttscore/app/TournamentScreen.kt"
s=p.read_text(encoding="utf-8")
if "private fun assignTournamentGroups" not in s:
    helper=r"""
private fun assignTournamentGroups(teams: List<Map<String, Any>>): List<Map<String, Any>> =
    teams.mapIndexed { index, team -> team + mapOf("group" to ("Group " + ('A' + (index / 4)))) }

private fun makeGroupStageFixtures(teams: List<Map<String, Any>>): List<Map<String, Any>> {
    val fixtures = mutableListOf<Map<String, Any>>()
    teams.groupBy { it["group"]?.toString() ?: "Group A" }.toSortedMap().forEach { (group, members) ->
        makeLeagueFixtures(members).forEach { fixture ->
            fixtures.add(fixture + mapOf("fixtureId" to (group.replace(" ", "") + "_" + fixtures.size), "group" to group))
        }
    }
    return fixtures
}
"""
    anchor="private fun makeKnockoutFixtures(teams: List<Map<String, Any>>): List<Map<String, Any>> {"
    if anchor not in s: raise SystemExit("Knockout fixture function not found")
    s=s.replace(anchor,helper+"\n"+anchor,1)
p.write_text(s,encoding="utf-8")
print("Group stage fixture helpers applied.")
