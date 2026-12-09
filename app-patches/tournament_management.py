from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
repo = root / "app/src/main/java/com/bttscore/app/FirebaseRepository.kt"
ui = root / "app/src/main/java/com/bttscore/app/TournamentScreen.kt"

main_text = main.read_text(encoding="utf-8")
if "import androidx.compose.foundation.horizontalScroll" not in main_text:
    main_text = main_text.replace("import androidx.compose.foundation.verticalScroll", "import androidx.compose.foundation.verticalScroll\nimport androidx.compose.foundation.horizontalScroll", 1)
if '"Tournaments"' not in main_text:
    old = 'listOf("Home", "Team Hub", "Matches", "Progress", "Squad", "Players", "Report", "Contact", "Settings").forEach { tab ->'
    new = 'Row(Modifier.horizontalScroll(rememberScrollState())) { listOf("Home", "Team Hub", "Tournaments", "Matches", "Progress", "Squad", "Players", "Report", "Contact", "Settings").forEach { tab ->'
    if old not in main_text:
        raise SystemExit("Navigation tab list insertion point missing")
    main_text = main_text.replace(old, new, 1)
    old_close = '''                    }
                }
            }
        ) { padding ->'''
    new_close = '''                    } }
                }
            }
        ) { padding ->'''
    if old_close not in main_text:
        raise SystemExit("Navigation row close insertion point missing")
    main_text = main_text.replace(old_close, new_close, 1)

old = '                "Team Hub" -> TeamHubScreen(firebase, cloudReady, Modifier.padding(padding))'
new = old + '\n                "Tournaments" -> TournamentScreen(firebase, cloudReady, Modifier.padding(padding))'
if '"Tournaments" -> TournamentScreen' not in main_text:
    if old not in main_text:
        raise SystemExit("Screen routing insertion point missing")
    main_text = main_text.replace(old, new, 1)
main.write_text(main_text, encoding="utf-8")

repo_text = repo.read_text(encoding="utf-8")
if "fun listenTournaments(" not in repo_text:
    insert = r'''
    // Public tournament directory; only the owning team's active admins may manage a tournament.
    fun listenTournaments(onData: (List<Map<String, Any>>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        return db.collection("tournaments").addSnapshotListener { snapshot, error ->
            if (error != null) { onError(error.localizedMessage ?: "Tournament directory unavailable."); return@addSnapshotListener }
            onData(snapshot?.documents.orEmpty().map { doc ->
                HashMap<String, Any>(doc.data.orEmpty()).apply { put("tournamentId", doc.id) }
            })
        }
    }

    fun createTournament(data: Map<String, Any>, onDone: () -> Unit, onError: (String) -> Unit) {
        val uid = auth.currentUser?.uid
        if (uid.isNullOrBlank()) { onError("Secure sign-in is not ready."); return }
        val ownerTeamId = data["ownerTeamId"]?.toString().orEmpty()
        val name = data["name"]?.toString()?.trim().orEmpty()
        val teams = data["teams"] as? List<*> ?: emptyList<Any>()
        val format = data["format"]?.toString().orEmpty()
        if (ownerTeamId.isBlank() || name.length !in 3..60 || teams.size !in 2..16 || format !in listOf("LEAGUE", "KNOCKOUT", "GROUP_KNOCKOUT")) {
            onError("Tournament details are incomplete or invalid."); return
        }
        val payload = HashMap(data)
        payload["createdByUid"] = uid
        payload["createdAt"] = FieldValue.serverTimestamp()
        payload["updatedAt"] = FieldValue.serverTimestamp()
        db.collection("tournaments").add(payload)
            .addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Tournament could not be created. Check team admin access.") }
    }

    fun updateTournamentFixtures(tournamentId: String, fixtures: List<Map<String, Any>>, onDone: () -> Unit, onError: (String) -> Unit) {
        if (tournamentId.isBlank()) { onError("Tournament ID is missing."); return }
        db.collection("tournaments").document(tournamentId).update(
            mapOf("fixtures" to fixtures, "updatedAt" to FieldValue.serverTimestamp())
        ).addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Tournament result could not be saved.") }
    }
'''
    pos = repo_text.rfind("\n}")
    if pos < 0: raise SystemExit("FirebaseRepository class closing brace missing")
    repo_text = repo_text[:pos] + "\n" + insert + repo_text[pos:]
    repo.write_text(repo_text, encoding="utf-8")

ui.write_text(r'''package com.bttscore.app

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.google.firebase.firestore.ListenerRegistration
import kotlin.math.max

private data class TournamentStanding(
    val teamId: String, val name: String, var played: Int = 0,
    var won: Int = 0, var drawn: Int = 0, var lost: Int = 0,
    var gf: Int = 0, var ga: Int = 0
) {
    val gd: Int get() = gf - ga
    val points: Int get() = won * 3 + drawn
}

@Composable
fun TournamentScreen(firebase: FirebaseRepository, cloudReady: Boolean, modifier: Modifier = Modifier) {
    var tournaments by remember { mutableStateOf<List<Map<String, Any>>>(emptyList()) }
    var teams by remember { mutableStateOf<List<Map<String, Any>>>(emptyList()) }
    var adminTeams by remember { mutableStateOf<List<Map<String, Any>>>(emptyList()) }
    var name by remember { mutableStateOf("") }
    var format by remember { mutableStateOf("LEAGUE") }
    var ownerTeamId by remember { mutableStateOf("") }
    var selectedTeamIds by remember { mutableStateOf(setOf<String>()) }
    var status by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var selectedTournament by remember { mutableStateOf<Map<String, Any>?>(null) }
    var resultFixture by remember { mutableStateOf<Map<String, Any>?>(null) }
    var homeScore by remember { mutableStateOf("0") }
    var awayScore by remember { mutableStateOf("0") }

    DisposableEffect(firebase, cloudReady) {
        var tournamentListener: ListenerRegistration? = null
        var teamsListener: ListenerRegistration? = null
        var adminListener: ListenerRegistration? = null
        if (cloudReady) {
            tournamentListener = firebase.listenTournaments({ tournaments = it }, { status = it })
            teamsListener = firebase.listenPublicTeams({ teams = it }, { status = it })
            adminListener = firebase.listenMyAdminTeams({ adminTeams = it }, { status = it })
        }
        onDispose { tournamentListener?.remove(); teamsListener?.remove(); adminListener?.remove() }
    }

    val activeAdminIds = adminTeams.mapNotNull { it["teamId"]?.toString() }.toSet()
    val activeTeams = teams.mapNotNull { row ->
        val id = row["teamId"]?.toString() ?: return@mapNotNull null
        val title = row["teamName"]?.toString() ?: row["name"]?.toString() ?: "Team"
        id to title
    }.distinctBy { it.first }
    val selectedTeams = activeTeams.filter { selectedTeamIds.contains(it.first) }
    val canCreate = cloudReady && !busy && name.trim().length >= 3 &&
        ownerTeamId in activeAdminIds && selectedTeams.size >= 2 &&
        (format == "LEAGUE" || (format == "KNOCKOUT" && (selectedTeams.size and (selectedTeams.size - 1)) == 0) || (format == "GROUP_KNOCKOUT" && selectedTeams.size >= 4 && selectedTeams.size % 4 == 0))

    Column(modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("TOURNAMENTS", style = MaterialTheme.typography.headlineMedium)
        Text("Create competitions across active teams, generate fixtures and record match results.")
        if (adminTeams.isNotEmpty()) {
            Card {
                Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("CREATE TOURNAMENT", style = MaterialTheme.typography.titleMedium)
                    OutlinedTextField(name, { name = it }, label = { Text("Tournament name") }, modifier = Modifier.fillMaxWidth())
                    Text("Organizer team")
                    adminTeams.forEach { team ->
                        val id = team["teamId"]?.toString().orEmpty()
                        val title = team["teamName"]?.toString() ?: team["name"]?.toString() ?: "Team"
                        Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                            RadioButton(selected = ownerTeamId == id, onClick = { ownerTeamId = id; selectedTeamIds = selectedTeamIds + id })
                            Text(title)
                        }
                    }
                    Text("Competition format")
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        FilterChip(selected = format == "LEAGUE", onClick = { format = "LEAGUE" }, label = { Text("League") })
                        FilterChip(selected = format == "KNOCKOUT", onClick = { format = "KNOCKOUT" }, label = { Text("Knockout") })
                        FilterChip(selected = format == "GROUP_KNOCKOUT", onClick = { format = "GROUP_KNOCKOUT" }, label = { Text("Groups + Knockout") })
                    }
                    Text("Select participating active teams (2–16)")
                    activeTeams.forEach { (id, title) ->
                        Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                            Checkbox(checked = id in selectedTeamIds, onCheckedChange = { checked ->
                                selectedTeamIds = if (checked) selectedTeamIds + id else selectedTeamIds - id
                            })
                            Text(title)
                        }
                    }
                    if (format == "KNOCKOUT") Text("Knockout requires 2, 4, 8 or 16 teams.")
                    if (format == "GROUP_KNOCKOUT") Text("Group stage requires 4, 8, 12 or 16 teams; teams are split into groups of four.")
                    Button(enabled = canCreate, onClick = {
                        busy = true
                        val participantRows = if (format == "GROUP_KNOCKOUT") assignTournamentGroups(selectedTeams.map { mapOf("teamId" to it.first, "teamName" to it.second) }) else selectedTeams.map { mapOf("teamId" to it.first, "teamName" to it.second) }
                        val fixtures = when (format) { "LEAGUE" -> makeLeagueFixtures(participantRows); "GROUP_KNOCKOUT" -> makeGroupStageFixtures(participantRows); else -> makeKnockoutFixtures(participantRows) }
                        val organizer = adminTeams.first { it["teamId"]?.toString() == ownerTeamId }
                        firebase.createTournament(mapOf(
                            "name" to name.trim(), "format" to format, "status" to "ACTIVE",
                            "ownerTeamId" to ownerTeamId,
                            "ownerTeamName" to (organizer["teamName"]?.toString() ?: organizer["name"]?.toString() ?: "Team"),
                            "teams" to participantRows, "fixtures" to fixtures,
                            "createdByUid" to firebase.currentUserId()
                        ), {
                            busy = false; status = "Tournament created and fixtures generated."
                            name = ""; selectedTeamIds = setOf(ownerTeamId)
                        }, { busy = false; status = it })
                    }, modifier = Modifier.fillMaxWidth()) { Text(if (busy) "Creating…" else "Generate Tournament") }
                }
            }
        } else {
            Text("Only an active team admin can create or edit tournaments. All users can view published tournaments.")
        }

        if (status.isNotBlank()) Text(status, color = MaterialTheme.colorScheme.primary)
        Text("PUBLIC TOURNAMENTS", style = MaterialTheme.typography.titleLarge)
        if (tournaments.isEmpty()) Text("No tournaments have been created yet.")
        LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(tournaments, key = { it["tournamentId"].toString() }) { tournament ->
                val id = tournament["tournamentId"]?.toString().orEmpty()
                val owner = tournament["ownerTeamId"]?.toString().orEmpty()
                val isOwnerAdmin = owner in activeAdminIds
                val participants = tournament["teams"] as? List<*> ?: emptyList<Any>()
                val title = tournament["name"]?.toString() ?: "Tournament"
                Card(onClick = { selectedTournament = tournament }, modifier = Modifier.fillMaxWidth()) {
                    Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(title, style = MaterialTheme.typography.titleMedium)
                        Text((tournament["format"]?.toString() ?: "LEAGUE") + " • " + participants.size + " teams")
                        Text("Organizer: " + (tournament["ownerTeamName"]?.toString() ?: "Team"))
                        Text(if (isOwnerAdmin) "Tap to manage fixtures and results" else "Tap to view table and fixtures")
                    }
                }
            }
        }
    }

    selectedTournament?.let { tournament ->
        val tournamentId = tournament["tournamentId"]?.toString().orEmpty()
        val owner = tournament["ownerTeamId"]?.toString().orEmpty()
        val canManage = owner in activeAdminIds
        val fixtureRows = tournament["fixtures"] as? List<*> ?: emptyList<Any>()
        val fixtures = fixtureRows.mapNotNull { it as? Map<String, Any> }
        val participants = (tournament["teams"] as? List<*>)?.mapNotNull { it as? Map<String, Any> } ?: emptyList()
        val isLeague = tournament["format"]?.toString() == "LEAGUE" || tournament["format"]?.toString() == "GROUP_KNOCKOUT"
        val standings = buildStandings(participants, fixtures)
        AlertDialog(
            onDismissRequest = { selectedTournament = null },
            title = { Text(tournament["name"]?.toString() ?: "Tournament") },
            text = {
                Column(Modifier.heightIn(max = 520.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (isLeague) {
                        Text("TABLE", style = MaterialTheme.typography.titleSmall)
                        standings.forEachIndexed { index, row ->
                            Text((index + 1).toString() + ". " + row.name + "  P" + row.played + "  GD " + row.gd + "  Pts " + row.points)
                        }
                    } else Text(if (tournament["format"]?.toString() == "GROUP_KNOCKOUT") "GROUP STAGE TABLE" else "KNOCKOUT BRACKET", style = MaterialTheme.typography.titleSmall)
                    HorizontalDivider()
                    Text("FIXTURES", style = MaterialTheme.typography.titleSmall)
                    fixtures.forEach { fixture ->
                        val home = fixture["homeTeamName"]?.toString() ?: "Home"
                        val away = fixture["awayTeamName"]?.toString() ?: "Away"
                        val played = fixture["homeScore"] is Number && fixture["awayScore"] is Number
                        val score = if (played) fixture["homeScore"].toString() + " - " + fixture["awayScore"].toString() else "vs"
                        Column {
                            Text((fixture["round"]?.toString() ?: "Round 1") + " • " + home + "  " + score + "  " + away)
                            if (canManage) TextButton(onClick = {
                                resultFixture = fixture
                                homeScore = (fixture["homeScore"]?.toString() ?: "0")
                                awayScore = (fixture["awayScore"]?.toString() ?: "0")
                            }) { Text(if (played) "EDIT RESULT" else "ADD RESULT") }
                        }
                    }
                }
            },
            confirmButton = { TextButton(onClick = { selectedTournament = null }) { Text("Close") } }
        )
        resultFixture?.let { fixture ->
            AlertDialog(
                onDismissRequest = { resultFixture = null },
                title = { Text("Enter match result") },
                text = {
                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text((fixture["homeTeamName"]?.toString() ?: "Home") + " vs " + (fixture["awayTeamName"]?.toString() ?: "Away"))
                        OutlinedTextField(homeScore, { homeScore = it.filter(Char::isDigit).take(2) }, label = { Text("Home goals") })
                        OutlinedTextField(awayScore, { awayScore = it.filter(Char::isDigit).take(2) }, label = { Text("Away goals") })
                    }
                },
                confirmButton = {
                    TextButton(enabled = !busy && homeScore.isNotBlank() && awayScore.isNotBlank(), onClick = {
                        val updated = fixtures.map { row ->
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
                        }, { busy = false; status = it })
                    }) { Text("Save Result") }
                },
                dismissButton = { TextButton(onClick = { resultFixture = null }) { Text("Cancel") } }
            )
        }
    }
}

private fun makeLeagueFixtures(teams: List<Map<String, Any>>): List<Map<String, Any>> {
    val rotation = teams.toMutableList()
    if (rotation.size % 2 != 0) rotation.add(mapOf("teamId" to "BYE", "teamName" to "BYE"))
    val size = rotation.size
    val rounds = size - 1
    val half = size / 2
    val fixtures = mutableListOf<Map<String, Any>>()
    for (round in 0 until rounds) {
        for (i in 0 until half) {
            val home = rotation[i]
            val away = rotation[size - 1 - i]
            if (home["teamId"] != "BYE" && away["teamId"] != "BYE") {
                fixtures.add(mapOf(
                    "fixtureId" to fixtures.size.toString(),
                    "round" to ("Round " + (round + 1)),
                    "homeTeamId" to home["teamId"].toString(), "homeTeamName" to home["teamName"].toString(),
                    "awayTeamId" to away["teamId"].toString(), "awayTeamName" to away["teamName"].toString(),
                    "status" to "SCHEDULED"
                ))
            }
        }
        val last = rotation.removeAt(rotation.lastIndex)
        rotation.add(1, last)
    }
    return fixtures
}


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

private fun makeKnockoutFixtures(teams: List<Map<String, Any>>): List<Map<String, Any>> {
    val fixtures = mutableListOf<Map<String, Any>>()
    for (i in teams.indices step 2) {
        val home = teams[i]
        val away = teams[i + 1]
        fixtures.add(mapOf(
            "fixtureId" to i.toString(), "round" to "Quarter/Opening Round",
            "homeTeamId" to home["teamId"].toString(), "homeTeamName" to home["teamName"].toString(),
            "awayTeamId" to away["teamId"].toString(), "awayTeamName" to away["teamName"].toString(),
            "status" to "SCHEDULED"
        ))
    }
    return fixtures
}

private fun buildStandings(
    teams: List<Map<String, Any>>,
    fixtures: List<Map<String, Any>>
): List<TournamentStanding> {
    val rows = teams.mapNotNull { team ->
        val id = team["teamId"]?.toString() ?: return@mapNotNull null
        TournamentStanding(id, team["teamName"]?.toString() ?: "Team")
    }.associateBy { it.teamId }.toMutableMap()
    fixtures.forEach { fixture ->
        val hs = fixture["homeScore"] as? Number ?: return@forEach
        val ascore = fixture["awayScore"] as? Number ?: return@forEach
        val home = rows[fixture["homeTeamId"]?.toString()] ?: return@forEach
        val away = rows[fixture["awayTeamId"]?.toString()] ?: return@forEach
        home.played++; away.played++
        home.gf += hs.toInt(); home.ga += ascore.toInt()
        away.gf += ascore.toInt(); away.ga += hs.toInt()
        if (hs.toInt() > ascore.toInt()) { home.won++; away.lost++ }
        else if (hs.toInt() < ascore.toInt()) { away.won++; home.lost++ }
        else { home.drawn++; away.drawn++ }
    }
    return rows.values.sortedWith(compareByDescending<TournamentStanding> { it.points }
        .thenByDescending { it.gd }.thenByDescending { it.gf }.thenBy { it.name })
}
''', encoding="utf-8")
print("Tournament foundation UI and Firebase integration patch applied.")
