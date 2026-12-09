package com.bttscore.app

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import coil.compose.AsyncImage


import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp

data class PlayerMatchRating(
    val matchId: Long,
    val playerId: Long,
    val userUid: String,
    val originalRating: Int,
    val displayRating: Int,
    val boosterTier: String,
    val boosterPercent: Int,
    val goals: Int,
    val assists: Int,
    val saves: Int,
    val tackles: Int,
    val keyPasses: Int,
    val createdAtMillis: Long
)

data class PlayerReward(
    val playerId: Long,
    val userUid: String,
    val xp: Int,
    val coins: Int,
    val originalRating: Int,
    val boosterTier: String,
    val boosterPercent: Int
)

@Composable
fun PlayerProfilesScreen(
    firebase: FirebaseRepository,
    players: List<Player>,
    matches: List<MatchRecord>,
    events: List<MatchEvent>,
    reward: PlayerReward?,
    ratingHistory: List<PlayerMatchRating>,
    currentUid: String,
    onEnsureWallet: (Long) -> Unit,
    onBuyBooster: (Long, String) -> Unit,
    modifier: Modifier = Modifier
) {
    var selectedId by remember { mutableStateOf<Long?>(null) }
    val context = LocalContext.current
    var photoUrl by remember { mutableStateOf("") }
    var coverPhotoUrl by remember { mutableStateOf("") }
    var photoStatus by remember { mutableStateOf("") }
    var uploadingPhoto by remember { mutableStateOf(false) }
    var profileBio by remember { mutableStateOf("") }
    var profileFoot by remember { mutableStateOf("Right") }
    var profileCity by remember { mutableStateOf("") }
    var savingProfile by remember { mutableStateOf(false) }
    val photoPicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) {
            uploadingPhoto = true
            photoStatus = "Uploading profile photo…"
            firebase.uploadProfileImage(context, uri,
                onDone = { url -> photoUrl = url; uploadingPhoto = false; photoStatus = "Profile photo updated." },
                onError = { error -> uploadingPhoto = false; photoStatus = error }
            )
        }
    }
    val coverPicker = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri ->
        if (uri != null) {
            uploadingPhoto = true
            photoStatus = "Uploading profile cover…"
            firebase.uploadProfileImage(context, uri,
                onDone = { url -> coverPhotoUrl = url; uploadingPhoto = false; photoStatus = "Profile cover updated." },
                onError = { error -> uploadingPhoto = false; photoStatus = error },
                imageKind = "cover"
            )
        }
    }
    val selected = players.firstOrNull { it.id == selectedId }
    DisposableEffect(selected?.userId) {
        val uid = selected?.userId.orEmpty()
        if (uid.isBlank()) {
            photoUrl = ""
            coverPhotoUrl = ""
            onDispose { }
        } else {
            val listener = firebase.listenUserProfile(uid, { profile ->
                photoUrl = profile["photoUrl"]?.toString().orEmpty()
                coverPhotoUrl = profile["coverPhotoUrl"]?.toString().orEmpty()
                profileBio = profile["bio"]?.toString().orEmpty()
                profileFoot = profile["preferredFoot"]?.toString() ?: "Right"
                profileCity = profile["city"]?.toString().orEmpty()
            }, { photoStatus = it })
            onDispose { listener.remove() }
        }
    }
    LaunchedEffect(selected?.id, selected?.userId, currentUid) {
        if (selected != null && currentUid.isNotBlank() && selected.userId == currentUid && selected.accountType == "REGISTERED") onEnsureWallet(selected.id)
    }
    val ink = Color(0xFF090D14)
    val panel = Color(0xFF151D2A)
    val white = Color(0xFFF4F7FB)
    val blue = Color(0xFF70C8FF)

    LazyColumn(
        modifier.fillMaxSize().background(ink).padding(horizontal = 16.dp),
        contentPadding = PaddingValues(vertical = 18.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Text("PLAYER CENTRE", color = blue, style = MaterialTheme.typography.labelLarge)
            Text("Player Profiles", color = white, style = MaterialTheme.typography.headlineMedium)
            Text("Choose a squad member to view recorded career statistics.", color = Color(0xFF9FB4C9))
        }
        if (players.isEmpty()) {
            item { Text("No players found. Add players to the squad first.", color = white) }
        }
        items(players.sortedBy { it.number.toIntOrNull() ?: Int.MAX_VALUE }, key = { it.id }) { player ->
            val rows = events.filter { it.playerName.equals(player.name, true) }
            val goals = rows.count { it.eventType.equals("Goal", true) }
            val assists = rows.count { it.eventType.equals("Assist", true) }
            val matchesPlayed = rows.map { it.matchId }.distinct().size
            Card(
                modifier = Modifier.fillMaxWidth().clickable { selectedId = if (selectedId == player.id) null else player.id },
                colors = CardDefaults.cardColors(containerColor = panel),
                shape = RoundedCornerShape(14.dp)
            ) {
                Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text(player.name, color = white, style = MaterialTheme.typography.titleMedium)
                        Text("#${player.number} • ${player.position}", color = Color(0xFF9FB4C9))
                        Text("${matchesPlayed} match events • ${goals} goals • ${assists} assists", color = blue, style = MaterialTheme.typography.bodySmall)
                    }
                    Text(if (selectedId == player.id) "CLOSE" else "VIEW", color = blue, style = MaterialTheme.typography.labelMedium)
                }
            }
        }
        selected?.let { player ->
            val rows = events.filter { it.playerName.equals(player.name, true) }
            val matchIds = rows.map { it.matchId }.distinct()
            val appearances = matchIds.size
            val goals = rows.count { it.eventType.equals("Goal", true) }
            val assists = rows.count { it.eventType.equals("Assist", true) }
            val saves = rows.count { it.eventType.equals("Save", true) || it.eventType.equals("Super Save", true) }
            val tackles = rows.count { it.eventType.equals("Tackle", true) }
            val keyPasses = rows.count { it.eventType.equals("Key Pass", true) }
            val completedMatches = matches.filter { it.id in matchIds && it.status.equals("Completed", true) }
            item {
                Card(colors = CardDefaults.cardColors(containerColor = panel), shape = RoundedCornerShape(18.dp)) {
                    Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text("PLAYER CAREER CARD", color = blue, style = MaterialTheme.typography.labelLarge)
                        if (coverPhotoUrl.isNotBlank()) {
                            AsyncImage(model = coverPhotoUrl, contentDescription = "Player profile cover photo",
                                modifier = Modifier.fillMaxWidth().height(132.dp), contentScale = androidx.compose.ui.layout.ContentScale.Crop)
                        }
                        if (photoUrl.isNotBlank()) {
                            AsyncImage(model = photoUrl, contentDescription = "Player profile photo",
                                modifier = Modifier.size(104.dp).background(panel, RoundedCornerShape(52.dp)))
                        }
                        Text(player.name, color = white, style = MaterialTheme.typography.headlineSmall)
                        if (profileBio.isNotBlank()) Text(profileBio, color = Color(0xFFB7C8D9), style = MaterialTheme.typography.bodyMedium)
                        Text(
                            listOf(profileCity.takeIf { it.isNotBlank() }, "Preferred foot: $profileFoot").filterNotNull().joinToString(" • "),
                            color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall
                        )
                        if (player.accountType == "REGISTERED" && player.userId == currentUid && currentUid.isNotBlank()) {
                            OutlinedButton(enabled = !uploadingPhoto, onClick = { photoPicker.launch("image/*") }) {
                                Text(if (uploadingPhoto) "UPLOADING…" else "CHANGE PROFILE PHOTO")
                            }
                            OutlinedButton(enabled = !uploadingPhoto, onClick = { coverPicker.launch("image/*") }) {
                                Text(if (uploadingPhoto) "UPLOADING…" else "CHANGE PROFILE COVER")
                            }
                            OutlinedTextField(
                                value = profileBio, onValueChange = { if (it.length <= 160) profileBio = it },
                                label = { Text("About me (160 characters)") }, modifier = Modifier.fillMaxWidth(),
                                minLines = 2, maxLines = 3
                            )
                            OutlinedTextField(
                                value = profileCity, onValueChange = { if (it.length <= 60) profileCity = it },
                                label = { Text("City / Area") }, modifier = Modifier.fillMaxWidth(), singleLine = true
                            )
                            Text("Preferred foot", color = Color(0xFFB7C8D9), style = MaterialTheme.typography.bodySmall)
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                listOf("Right", "Left", "Both").forEach { foot ->
                                    FilterChip(selected = profileFoot == foot, onClick = { profileFoot = foot }, label = { Text(foot) })
                                }
                            }
                            Button(
                                enabled = !savingProfile,
                                onClick = {
                                    savingProfile = true
                                    firebase.updatePlayerProfileDetails(profileBio, profileCity, profileFoot,
                                        { savingProfile = false; photoStatus = "Player profile details saved." },
                                        { savingProfile = false; photoStatus = it })
                                },
                                modifier = Modifier.fillMaxWidth()
                            ) { Text(if (savingProfile) "SAVING…" else "SAVE PROFILE DETAILS") }
                            if (photoStatus.isNotBlank()) Text(photoStatus, color = blue, style = MaterialTheme.typography.bodySmall)
                        }
                        Text("#${player.number} • ${player.position}", color = Color(0xFF9FB4C9))
                        HorizontalDivider(color = Color(0xFF263548))
                        Text("RECORDED PERFORMANCE", color = blue, style = MaterialTheme.typography.labelLarge)
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            ProfileStat("GOALS", goals.toString(), Modifier.weight(1f))
                            ProfileStat("ASSISTS", assists.toString(), Modifier.weight(1f))
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            ProfileStat("MATCHES WITH EVENTS", appearances.toString(), Modifier.weight(1f))
                            ProfileStat("COMPLETED", completedMatches.size.toString(), Modifier.weight(1f))
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            ProfileStat("SAVES", saves.toString(), Modifier.weight(1f))
                            ProfileStat("TACKLES", tackles.toString(), Modifier.weight(1f))
                            ProfileStat("KEY PASSES", keyPasses.toString(), Modifier.weight(1f))
                        }

                        if (player.accountType == "REGISTERED" && player.userId == currentUid && currentUid.isNotBlank()) {
                            HorizontalDivider(color = Color(0xFF263548))
                            Text("REWARDS & RATING", color = blue, style = MaterialTheme.typography.labelLarge)
                            Text("MATCH RATING HISTORY", color = blue, style = MaterialTheme.typography.titleSmall)
                            val personalRatings = ratingHistory.filter { it.playerId == player.id && it.userUid == currentUid }
                            if (personalRatings.isEmpty()) {
                                Text("No completed-match rating history yet. Ratings appear after an admin distributes match rewards.", color = Color(0xFFB7C8D9), style = MaterialTheme.typography.bodySmall)
                            } else {
                                personalRatings.take(20).forEach { record ->
                                    val match = matches.firstOrNull { it.id == record.matchId }
                                    val dateLabel = if (match?.date?.isNotBlank() == true) match.date else if (record.createdAtMillis > 0L) java.text.SimpleDateFormat("dd MMM yyyy", java.util.Locale.getDefault()).format(java.util.Date(record.createdAtMillis)) else "Date unavailable"
                                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                            Text("vs ${match?.opponent ?: "Match #${record.matchId}"}", color = white, style = MaterialTheme.typography.titleSmall)
                                            Text("${formatPlayerRating(record.originalRating)} → ${formatPlayerRating(record.displayRating)}", color = Color(0xFFFFC857), style = MaterialTheme.typography.titleMedium)
                                        }
                                        Text("$dateLabel • Original ${formatPlayerRating(record.originalRating)} • Display ${formatPlayerRating(record.displayRating)}", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                                        Text(if (record.boosterTier == "NONE") "No booster used" else "${record.boosterTier} booster applied (+${record.boosterPercent}%)", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                                        Text("G ${record.goals}  •  A ${record.assists}  •  Saves ${record.saves}  •  Tackles ${record.tackles}  •  Key passes ${record.keyPasses}", color = Color(0xFFB7C8D9), style = MaterialTheme.typography.bodySmall)
                                    }
                                    HorizontalDivider(color = Color(0xFF263548))
                                }
                            }
                            if (reward != null && reward.playerId == player.id) {
                                val displayRating = (reward.originalRating * (100 + reward.boosterPercent) / 100).coerceAtMost(100)
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    ProfileStat("XP", reward.xp.toString(), Modifier.weight(1f))
                                    ProfileStat("COINS", reward.coins.toString(), Modifier.weight(1f))
                                    ProfileStat("ORIGINAL", formatPlayerRating(reward.originalRating), Modifier.weight(1f))
                                    ProfileStat("DISPLAY", formatPlayerRating(displayRating), Modifier.weight(1f))
                                }
                                if (reward.boosterTier != "NONE") {
                                    Text("${reward.boosterTier} BOOSTER ACTIVE • +${reward.boosterPercent}% (Original rating unchanged)", color = Color(0xFFFFC857), style = MaterialTheme.typography.bodySmall)
                                } else {
                                    Text("Buy one booster with earned coins. Only one booster can be active at a time.", color = Color(0xFFB7C8D9), style = MaterialTheme.typography.bodySmall)
                                    listOf(Triple("BRONZE", 100, 2), Triple("SILVER", 250, 5), Triple("GOLD", 450, 8), Triple("DIAMOND", 700, 10)).forEach { offer ->
                                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
                                            Column(Modifier.weight(1f)) {
                                                Text("${offer.first} • +${offer.third}% rating", color = white, style = MaterialTheme.typography.labelLarge)
                                                Text("${offer.second} coins", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                                            }
                                            Button(
                                                enabled = reward.boosterTier == "NONE" && reward.coins >= offer.second,
                                                onClick = { onBuyBooster(player.id, offer.first) }
                                            ) { Text("BUY") }
                                        }
                                    }
                                }
                            } else {
                                Text("Setting up your secure reward wallet…", color = Color(0xFFB7C8D9), style = MaterialTheme.typography.bodySmall)
                            }
                        } else if (player.accountType != "REGISTERED") {
                            Text("Link a registered player account to use personal XP, coins and boosters.", color = Color(0xFF8FA4B9), style = MaterialTheme.typography.bodySmall)
                        }
                        Text("Match-by-match record", color = blue, style = MaterialTheme.typography.titleSmall)
                        if (rows.isEmpty()) Text("No match events recorded for this player yet.", color = Color(0xFFB7C8D9))
                        rows.groupBy { it.matchId }.toSortedMap().forEach { (matchId, matchRows) ->
                            val match = matches.firstOrNull { it.id == matchId }
                            Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                Text("vs ${match?.opponent ?: "Match #$matchId"} • ${match?.date ?: ""}", color = white)
                                Text(matchRows.joinToString("  •  ") { "${it.eventType} ${it.minute}".trim() }, color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                            }
                            HorizontalDivider(color = Color(0xFF263548))
                        }
                        Text("Match statistics reflect recorded events; they do not confirm official attendance. XP, coins and booster rating are shown for the linked registered account. Awards and transfer history are not connected yet.", color = Color(0xFF8FA4B9), style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
    }
}

@Composable
private fun ProfileStat(label: String, value: String, modifier: Modifier = Modifier) {
    Card(modifier, colors = CardDefaults.cardColors(containerColor = Color(0xFF202D3E)), shape = RoundedCornerShape(12.dp)) {
        Column(Modifier.fillMaxWidth().padding(10.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) {
            Text(value, color = Color(0xFFF4F7FB), style = MaterialTheme.typography.titleLarge)
            Text(label, color = Color(0xFF9FB4C9), style = MaterialTheme.typography.labelSmall)
        }
    }
}
