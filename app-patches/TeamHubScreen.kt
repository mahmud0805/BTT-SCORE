package com.bttscore.app
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.google.firebase.firestore.ListenerRegistration
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import coil.compose.AsyncImage

@Composable
fun TeamHubScreen(firebase: FirebaseRepository, cloudReady: Boolean, modifier: Modifier = Modifier) {
    var teams by remember { mutableStateOf<List<Map<String, Any>>>(emptyList()) }
    var adminTeams by remember { mutableStateOf<List<Map<String, Any>>>(emptyList()) }
    var isPlatformAdmin by remember { mutableStateOf(false) }
    var registrationRequests by remember { mutableStateOf<List<Map<String, Any>>>(emptyList()) }
    var selectedTeam by remember { mutableStateOf<Map<String, Any>?>(null) }
    var teamName by remember { mutableStateOf("") }
    var location by remember { mutableStateOf("") }
    var adminName by remember { mutableStateOf("") }
    var playerName by remember { mutableStateOf("") }
    var jersey by remember { mutableStateOf("") }
    var position by remember { mutableStateOf("Forward") }
    var status by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    DisposableEffect(firebase, cloudReady) {
        var listener: ListenerRegistration? = null
        var adminListener: ListenerRegistration? = null
        var registrationListener: ListenerRegistration? = null
        if (cloudReady) {
            listener = firebase.listenPublicTeams({ teams = it }, { status = it })
            adminListener = firebase.listenMyAdminTeams({ adminTeams = it }, { status = it })
            firebase.checkPlatformAdmin { allowed ->
                isPlatformAdmin = allowed
                if (allowed) registrationListener = firebase.listenPendingTeamRegistrations({ registrationRequests = it }, { status = it })
            }
        }
        onDispose { listener?.remove(); adminListener?.remove(); registrationListener?.remove() }
    }
    Column(modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        PlayerAccountCard(firebase, onStatus = { status = it })
        Text("TEAM HUB", style = MaterialTheme.typography.headlineMedium)
        Text("Find a team, request to join, or register a new team.")
        OutlinedTextField(teamName, { teamName = it }, label = { Text("New team name") }, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(location, { location = it }, label = { Text("Location (optional)") }, modifier = Modifier.fillMaxWidth())
        OutlinedTextField(adminName, { adminName = it }, label = { Text("Your name (team admin)") }, modifier = Modifier.fillMaxWidth())
        Button(enabled = cloudReady && !busy && teamName.trim().length >= 3 && adminName.trim().length >= 2,
            onClick = {
                busy = true
                firebase.requestTeamRegistration(teamName, location, adminName,
                    { busy = false; status = "Registration request submitted for review."; teamName = ""; location = ""; adminName = "" },
                    { busy = false; status = it })
            }, modifier = Modifier.fillMaxWidth()) { Text("Request Team Registration") }
        HorizontalDivider()
        if (isPlatformAdmin) {
            HorizontalDivider()
            Text("PLATFORM ADMIN • REGISTRATION QUEUE", style = MaterialTheme.typography.titleLarge)
            if (registrationRequests.isEmpty()) Text("No pending team registrations.")
            registrationRequests.forEach { request ->
                TeamRegistrationReviewCard(firebase, request, onStatus = { status = it })
            }
        }
        if (adminTeams.isNotEmpty()) {
            HorizontalDivider()
            Text("TEAM ADMIN • JOIN REQUESTS", style = MaterialTheme.typography.titleLarge)
            adminTeams.forEach { adminTeam ->
                TeamJoinRequestPanel(firebase, adminTeam, onStatus = { status = it })
                TeamSquadPanel(firebase, adminTeam, onStatus = { status = it })
                TeamBrandingPanel(firebase, adminTeam, onStatus = { status = it })
            }
        }
        Text("ACTIVE TEAMS", style = MaterialTheme.typography.titleLarge)
        if (teams.isEmpty()) Text("No active teams are listed yet.")
        LazyColumn(Modifier.heightIn(max = 240.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(teams, key = { it["teamId"].toString() }) { team ->
                val name = team["teamName"]?.toString() ?: team["name"]?.toString() ?: "Team"
                Card(onClick = { selectedTeam = team }, modifier = Modifier.fillMaxWidth()) {
                    Column(Modifier.fillMaxWidth()) {
                        val coverUrl = team["coverPhotoUrl"]?.toString().orEmpty()
                        val logoUrl = team["logoUrl"]?.toString().orEmpty()
                        if (coverUrl.isNotBlank()) {
                            AsyncImage(
                                model = coverUrl,
                                contentDescription = "$name cover photo",
                                modifier = Modifier.fillMaxWidth().height(112.dp),
                                contentScale = ContentScale.Crop
                            )
                        }
                        Row(
                            Modifier.fillMaxWidth().padding(12.dp),
                            horizontalArrangement = Arrangement.spacedBy(12.dp),
                            verticalAlignment = androidx.compose.ui.Alignment.CenterVertically
                        ) {
                            if (logoUrl.isNotBlank()) {
                                AsyncImage(
                                    model = logoUrl,
                                    contentDescription = "$name logo",
                                    modifier = Modifier.size(56.dp),
                                    contentScale = ContentScale.Fit
                                )
                            }
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                Text(name, style = MaterialTheme.typography.titleMedium)
                                team["location"]?.toString()?.takeIf { it.isNotBlank() }?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
                                Text(if (selectedTeam?.get("teamId") == team["teamId"]) "Selected • Request to join below" else "Tap to view join option", style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                }
            }
        }
        selectedTeam?.let { team ->
            Text("Join ${team["teamName"] ?: team["name"] ?: "selected team"}", style = MaterialTheme.typography.titleMedium)
            OutlinedTextField(playerName, { playerName = it }, label = { Text("Player name") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(jersey, { jersey = it }, label = { Text("Jersey number") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(position, { position = it }, label = { Text("Position") }, modifier = Modifier.fillMaxWidth())
            Button(enabled = cloudReady && !busy && playerName.trim().length >= 2,
                onClick = {
                    busy = true
                    firebase.requestToJoinTeam(team["teamId"].toString(), playerName, jersey, position,
                        { busy = false; status = "Join request submitted."; playerName = ""; jersey = "" },
                        { busy = false; status = it })
                }, modifier = Modifier.fillMaxWidth()) { Text("Send Join Request") }
        }
        if (status.isNotBlank()) Text(status, color = MaterialTheme.colorScheme.primary)
    }
}


@Composable
private fun TeamJoinRequestPanel(
    firebase: FirebaseRepository,
    team: Map<String, Any>,
    onStatus: (String) -> Unit
) {
    val teamId = team["teamId"]?.toString() ?: return
    val teamName = team["teamName"]?.toString() ?: team["name"]?.toString() ?: "Team"
    var requests by remember(teamId) { mutableStateOf<List<Map<String, Any>>>(emptyList()) }
    var busyId by remember(teamId) { mutableStateOf("") }
    DisposableEffect(firebase, teamId) {
        val listener = firebase.listenPendingJoinRequests(teamId, { requests = it }, { onStatus(it) })
        onDispose { listener.remove() }
    }
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(teamName, style = MaterialTheme.typography.titleMedium)
            if (requests.isEmpty()) Text("No pending join requests.")
            requests.forEach { request ->
                val requestId = request["requestId"]?.toString().orEmpty()
                Text(request["playerName"]?.toString() ?: "Player")
                Text("Jersey: ${request["jerseyNumber"] ?: "—"} • ${request["position"] ?: "—"}")
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button(enabled = busyId.isEmpty(), onClick = {
                        busyId = requestId
                        firebase.reviewJoinRequest(teamId, requestId, true,
                            { busyId = ""; onStatus("Player approved and added to team.") },
                            { busyId = ""; onStatus(it) })
                    }) { Text(if (busyId == requestId) "Working…" else "Approve") }
                    OutlinedButton(enabled = busyId.isEmpty(), onClick = {
                        busyId = requestId
                        firebase.reviewJoinRequest(teamId, requestId, false,
                            { busyId = ""; onStatus("Join request rejected.") },
                            { busyId = ""; onStatus(it) })
                    }) { Text("Reject") }
                }
                HorizontalDivider()
            }
        }
    }
}


@Composable
private fun TeamSquadPanel(firebase: FirebaseRepository, team: Map<String, Any>, onStatus: (String) -> Unit) {
    val teamId = team["teamId"]?.toString().orEmpty()
    val teamName = team["teamName"]?.toString() ?: "Team"
    var players by remember(teamId) { mutableStateOf<List<Map<String, Any>>>(emptyList()) }
    var removingId by remember(teamId) { mutableStateOf("") }
    DisposableEffect(firebase, teamId) {
        val listener = firebase.listenTeamPlayers(teamId, { players = it }, { onStatus(it) })
        onDispose { listener.remove() }
    }
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("$teamName • SQUAD", style = MaterialTheme.typography.titleMedium)
            Text("Players: ${players.size}")
            if (players.isEmpty()) Text("No approved players in this squad yet.")
            players.forEach { player ->
                val playerId = player["playerId"]?.toString().orEmpty()
                val playerUid = player["userUid"]?.toString().orEmpty()
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Column(Modifier.weight(1f)) {
                        Text(player["name"]?.toString() ?: "Player", style = MaterialTheme.typography.bodyLarge)
                        Text("#${player["jerseyNumber"] ?: "—"} • ${player["position"] ?: "—"}")
                    }
                    TextButton(enabled = removingId.isEmpty() && playerId.isNotBlank() && playerUid.isNotBlank(),
                        onClick = {
                            removingId = playerId
                            firebase.removeTeamPlayer(teamId, playerId, playerUid,
                                { removingId = ""; onStatus("Player removed from $teamName squad.") },
                                { removingId = ""; onStatus(it) })
                        }) { Text(if (removingId == playerId) "Removing…" else "Remove") }
                }
                HorizontalDivider()
            }
        }
    }
}

@Composable
private fun TeamRegistrationReviewCard(
    firebase: FirebaseRepository,
    request: Map<String, Any>,
    onStatus: (String) -> Unit
) {
    val requestId = request["requestId"]?.toString().orEmpty()
    var busy by remember(requestId) { mutableStateOf(false) }
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text(request["teamName"]?.toString() ?: "Team request", style = MaterialTheme.typography.titleMedium)
            Text("Admin: ${request["adminDisplayName"] ?: "—"}")
            Text("Location: ${request["location"] ?: "—"}")
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(enabled = !busy && requestId.isNotBlank(), onClick = {
                    busy = true
                    firebase.reviewTeamRegistration(requestId, true,
                        { busy = false; onStatus("Team approved. Team and first admin membership created.") },
                        { busy = false; onStatus(it) })
                }) { Text(if (busy) "Working…" else "Approve") }
                OutlinedButton(enabled = !busy && requestId.isNotBlank(), onClick = {
                    busy = true
                    firebase.reviewTeamRegistration(requestId, false,
                        { busy = false; onStatus("Team registration rejected.") },
                        { busy = false; onStatus(it) })
                }) { Text("Reject") }
            }
        }
    }
}


@Composable
private fun PlayerAccountCard(firebase: FirebaseRepository, onStatus: (String) -> Unit) {
    var email by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    var refresh by remember { mutableIntStateOf(0) }
    val context = LocalContext.current
    val anonymous = firebase.isCurrentUserAnonymous()
    val currentEmail = firebase.currentUserEmail()
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("PLAYER ACCOUNT", style = MaterialTheme.typography.titleMedium)
            if (anonymous) {
                Text("Guest session • not yet protected by a password")
                Text("Create an account below to keep the same player ID, team membership and join requests when changing phones or reinstalling.", style = MaterialTheme.typography.bodySmall)
            } else {
                Text("Signed in: $currentEmail")
                Text("Your player account is linked to a permanent sign-in.", style = MaterialTheme.typography.bodySmall)
            }
            OutlinedTextField(email, { email = it }, label = { Text("Email address") }, singleLine = true, enabled = !busy, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(password, { password = it }, label = { Text(if (anonymous) "Create password (6+ characters)" else "Password") }, singleLine = true, enabled = !busy, visualTransformation = androidx.compose.ui.text.input.PasswordVisualTransformation(), modifier = Modifier.fillMaxWidth())
            if (anonymous) {
                Button(enabled = !busy && email.isNotBlank() && password.length >= 6, onClick = {
                    busy = true
                    firebase.linkCurrentAccount(email, password,
                        { busy = false; password = ""; refresh++; message = "Account secured. Your existing player identity is preserved." },
                        { busy = false; message = it })
                }, modifier = Modifier.fillMaxWidth()) { Text(if (busy) "SECURING…" else "CREATE & SECURE ACCOUNT") }
                TextButton(enabled = !busy && email.isNotBlank() && password.isNotBlank(), onClick = {
                    busy = true
                    firebase.signInPlayerAccount(email, password,
                        { (context as? android.app.Activity)?.recreate() },
                        { busy = false; message = it })
                }) { Text("LOGIN TO EXISTING ACCOUNT") }
                Text("Note: logging into a different existing account switches player identity; guest data is not automatically merged. Use Create & Secure to preserve this guest identity.", style = MaterialTheme.typography.bodySmall)
            } else {
                TextButton(enabled = !busy && email.isNotBlank(), onClick = {
                    busy = true
                    firebase.sendPlayerPasswordReset(email,
                        { busy = false; message = "Password reset email sent if the address is registered." },
                        { busy = false; message = it })
                }) { Text("SEND PASSWORD RESET EMAIL") }
            }
            if (message.isNotBlank()) Text(message, color = MaterialTheme.colorScheme.primary)
        }
    }
}

@Composable
private fun TeamBrandingPanel(firebase: FirebaseRepository, membership: Map<String, Any>, onStatus: (String) -> Unit) {
    val teamId = membership["teamId"]?.toString().orEmpty()
    val context = LocalContext.current
    var team by remember(teamId) { mutableStateOf<Map<String, Any>>(emptyMap()) }
    var busy by remember(teamId) { mutableStateOf("") }
    var error by remember(teamId) { mutableStateOf("") }
    DisposableEffect(firebase, teamId) {
        if (teamId.isBlank()) return@DisposableEffect onDispose { }
        val listener = firebase.listenTeamDetails(teamId, { team = it }, { error = it })
        onDispose { listener.remove() }
    }
    val logoPicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null && busy.isEmpty()) {
            busy = "logo"; error = ""
            firebase.uploadTeamImage(context, teamId, "logo", uri,
                { busy = ""; error = "Team logo updated successfully."; onStatus(error) },
                { busy = ""; error = it })
        }
    }
    val coverPicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null && busy.isEmpty()) {
            busy = "cover"; error = ""
            firebase.uploadTeamImage(context, teamId, "cover", uri,
                { busy = ""; error = "Team cover photo updated successfully."; onStatus(error) },
                { busy = ""; error = it })
        }
    }
    val teamName = team["teamName"]?.toString() ?: membership["teamName"]?.toString() ?: "Team"
    Card(modifier = Modifier.fillMaxWidth()) {
        Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("$teamName • TEAM BRANDING", style = MaterialTheme.typography.titleMedium)
            val coverUrl = team["coverPhotoUrl"]?.toString().orEmpty()
            if (coverUrl.isNotBlank()) {
                AsyncImage(model = coverUrl, contentDescription = "Team cover photo", modifier = Modifier.fillMaxWidth().height(120.dp), contentScale = ContentScale.Crop)
            } else Text("No team cover photo added yet.")
            Button(enabled = busy.isEmpty() && teamId.isNotBlank(), onClick = { coverPicker.launch("image/*") }, modifier = Modifier.fillMaxWidth()) {
                Text(if (busy == "cover") "Uploading cover…" else "Upload / Change Cover Photo")
            }
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(12.dp), verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                val logoUrl = team["logoUrl"]?.toString().orEmpty()
                if (logoUrl.isNotBlank()) {
                    AsyncImage(model = logoUrl, contentDescription = "Team logo", modifier = Modifier.size(72.dp), contentScale = ContentScale.Fit)
                } else Text("No logo")
                Button(enabled = busy.isEmpty() && teamId.isNotBlank(), onClick = { logoPicker.launch("image/*") }) {
                    Text(if (busy == "logo") "Uploading…" else "Upload / Change Logo")
                }
            }
            Text("JPEG, PNG or WebP • Maximum 5 MB per image", style = MaterialTheme.typography.bodySmall)
            if (error.isNotBlank()) Text(error, color = if (error.contains("successfully")) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.error)
        }
    }
}
