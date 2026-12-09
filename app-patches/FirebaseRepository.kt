package com.bttscore.app

import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.auth.EmailAuthProvider
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.ListenerRegistration
import com.google.firebase.firestore.FieldValue
import com.google.firebase.firestore.WriteBatch

class FirebaseRepository {
    private val auth = FirebaseAuth.getInstance()
    private val db = FirebaseFirestore.getInstance()

    fun currentUserId(): String = auth.currentUser?.uid.orEmpty()

    fun listenUserProfile(uid: String, onData: (Map<String, Any>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        return db.collection("userProfiles").document(uid).addSnapshotListener { snapshot, error ->
            if (error != null) { onError(error.localizedMessage ?: "Profile unavailable."); return@addSnapshotListener }
            onData(snapshot?.data.orEmpty())
        }
    }

    fun uploadProfileImage(
        context: android.content.Context,
        imageUri: android.net.Uri,
        onDone: (String) -> Unit,
        onError: (String) -> Unit,
        imageKind: String = "profile"
    ) {
        val user = auth.currentUser
        if (user == null) { onError("Please sign in before uploading a photo."); return }
        if (imageKind !in listOf("profile", "cover")) { onError("Profile image type is invalid."); return }
        val mimeType = context.contentResolver.getType(imageUri)?.lowercase()
        if (mimeType !in listOf("image/jpeg", "image/png", "image/webp")) {
            onError("Choose a JPEG, PNG, or WebP image."); return
        }
        Thread {
            try {
                val bytes = context.contentResolver.openInputStream(imageUri)?.use { it.readBytes() }
                    ?: throw IllegalStateException("Could not read the selected image.")
                if (bytes.isEmpty() || bytes.size > 5 * 1024 * 1024) {
                    throw IllegalArgumentException("Image must be smaller than 5 MB.")
                }
                user.getIdToken(false).addOnSuccessListener { tokenResult ->
                    Thread {
                        var connection: java.net.HttpURLConnection? = null
                        try {
                            val url = java.net.URL("${BuildConfig.SUPABASE_URL}/functions/v1/upload-profile-image")
                            connection = (url.openConnection() as java.net.HttpURLConnection).apply {
                                requestMethod = "POST"
                                connectTimeout = 20000
                                readTimeout = 30000
                                doOutput = true
                                setRequestProperty("Content-Type", mimeType!!)
                                setRequestProperty("apikey", BuildConfig.SUPABASE_PUBLISHABLE_KEY)
                                setRequestProperty("x-firebase-token", tokenResult.token.orEmpty())
                                setRequestProperty("x-image-kind", imageKind)
                                setFixedLengthStreamingMode(bytes.size)
                            }
                            connection.outputStream.use { it.write(bytes) }
                            val code = connection.responseCode
                            val body = (if (code in 200..299) connection.inputStream else connection.errorStream)
                                ?.bufferedReader()?.use { it.readText() }.orEmpty()
                            if (code !in 200..299) throw IllegalStateException(
                                org.json.JSONObject(body).optString("error", "Image upload failed ($code).")
                            )
                            val photoUrl = org.json.JSONObject(body).getString("url")
                            val profileField = if (imageKind == "cover") "coverPhotoUrl" else "photoUrl"
                            db.collection("userProfiles").document(user.uid).set(
                                mapOf(profileField to photoUrl, "updatedAt" to FieldValue.serverTimestamp()),
                                com.google.firebase.firestore.SetOptions.merge()
                            ).addOnSuccessListener { onDone(photoUrl) }
                                .addOnFailureListener { e -> onError(e.localizedMessage ?: "Photo uploaded but profile could not be updated.") }
                        } catch (e: Exception) {
                            onError(e.localizedMessage ?: "Image upload failed.")
                        } finally { connection?.disconnect() }
                    }.start()
                }.addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not verify your sign-in.") }
            } catch (e: Exception) {
                onError(e.localizedMessage ?: "Could not read the selected image.")
            }
        }.start()
    }

    fun updatePlayerProfileDetails(
        bio: String, city: String, preferredFoot: String,
        onDone: () -> Unit, onError: (String) -> Unit
    ) {
        val user = auth.currentUser
        if (user == null || user.isAnonymous) { onError("Secure your player account before editing profile details."); return }
        val safeBio = bio.trim()
        val safeCity = city.trim()
        if (safeBio.length > 160 || safeCity.length > 60 || preferredFoot !in listOf("Right", "Left", "Both")) {
            onError("Check the bio, city and preferred foot values."); return
        }
        db.collection("userProfiles").document(user.uid).set(
            mapOf(
                "bio" to safeBio,
                "city" to safeCity,
                "preferredFoot" to preferredFoot,
                "updatedAt" to FieldValue.serverTimestamp()
            ),
            com.google.firebase.firestore.SetOptions.merge()
        ).addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Profile details could not be saved.") }
    }

    fun listenTeamDetails(teamId: String, onData: (Map<String, Any>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        return db.collection("teams").document(teamId).addSnapshotListener { snapshot, error ->
            if (error != null) { onError(error.localizedMessage ?: "Team details unavailable."); return@addSnapshotListener }
            onData(snapshot?.data.orEmpty())
        }
    }

    fun uploadTeamImage(
        context: android.content.Context, teamId: String, imageKind: String, imageUri: android.net.Uri,
        onDone: (String) -> Unit, onError: (String) -> Unit
    ) {
        val user = auth.currentUser
        if (user == null) { onError("Please sign in as a team admin."); return }
        if (teamId.isBlank() || imageKind !in listOf("logo", "cover")) { onError("Team or image type is invalid."); return }
        val mimeType = context.contentResolver.getType(imageUri)?.lowercase()
        if (mimeType !in listOf("image/jpeg", "image/png", "image/webp")) { onError("Choose a JPEG, PNG, or WebP image."); return }
        Thread {
            try {
                val bytes = context.contentResolver.openInputStream(imageUri)?.use { it.readBytes() }
                    ?: throw IllegalStateException("Could not read the selected image.")
                if (bytes.isEmpty() || bytes.size > 5 * 1024 * 1024) throw IllegalArgumentException("Image must be 5 MB or smaller.")
                user.getIdToken(false).addOnSuccessListener { tokenResult ->
                    Thread {
                        var connection: java.net.HttpURLConnection? = null
                        try {
                            val url = java.net.URL("${BuildConfig.SUPABASE_URL}/functions/v1/upload-profile-image")
                            connection = (url.openConnection() as java.net.HttpURLConnection).apply {
                                requestMethod = "POST"; connectTimeout = 20000; readTimeout = 30000; doOutput = true
                                setRequestProperty("Content-Type", mimeType!!)
                                setRequestProperty("apikey", BuildConfig.SUPABASE_PUBLISHABLE_KEY)
                                setRequestProperty("x-firebase-token", tokenResult.token.orEmpty())
                                setRequestProperty("x-team-id", teamId)
                                setRequestProperty("x-image-kind", imageKind)
                                setFixedLengthStreamingMode(bytes.size)
                            }
                            connection.outputStream.use { it.write(bytes) }
                            val code = connection.responseCode
                            val body = (if (code in 200..299) connection.inputStream else connection.errorStream)?.bufferedReader()?.use { it.readText() }.orEmpty()
                            if (code !in 200..299) throw IllegalStateException(org.json.JSONObject(body).optString("error", "Team image upload failed ($code)."))
                            val imageUrl = org.json.JSONObject(body).getString("url")
                            val field = if (imageKind == "logo") "logoUrl" else "coverPhotoUrl"
                            db.collection("teams").document(teamId).update(mapOf(field to imageUrl, "updatedAt" to FieldValue.serverTimestamp()))
                                .addOnSuccessListener { onDone(imageUrl) }
                                .addOnFailureListener { e -> onError(e.localizedMessage ?: "Image uploaded but team profile could not be updated.") }
                        } catch (e: Exception) { onError(e.localizedMessage ?: "Team image upload failed.") }
                        finally { connection?.disconnect() }
                    }.start()
                }.addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not verify your sign-in.") }
            } catch (e: Exception) { onError(e.localizedMessage ?: "Could not read the selected image.") }
        }.start()
    }

    fun signInAnonymously(onReady: (String) -> Unit, onError: (String) -> Unit) {
        val current = auth.currentUser
        if (current != null) { onReady(current.uid); return }
        auth.signInAnonymously()
            .addOnSuccessListener { result -> onReady(result.user?.uid.orEmpty()) }
            .addOnFailureListener { error -> onError(error.localizedMessage ?: "Anonymous sign-in failed") }
    }

    fun signInAdmin(userId: String, password: String, onReady: () -> Unit, onError: (String) -> Unit) {
        val entered = userId.trim()
        val email = if (entered.equals("bttscore110", ignoreCase = true)) {
            "bttscore110@bttscore.app"
        } else {
            entered.lowercase()
        }
        if (!android.util.Patterns.EMAIL_ADDRESS.matcher(email).matches()) {
            onError("Enter a valid authorized admin email or use the legacy Admin ID.")
            return
        }
        if (password.isBlank()) { onError("Enter the admin password."); return }
        auth.signInWithEmailAndPassword(email, password)
            .addOnSuccessListener { result ->
                val user = result.user
                if (user == null) {
                    auth.signOut()
                    onError("Admin sign-in failed.")
                } else {
                    user.getIdToken(true)
                        .addOnSuccessListener { token ->
                            if (token.claims["admin"] == true) onReady()
                            else {
                                auth.signOut()
                                signInAnonymously({}, {})
                                onError("This account is not authorized as BTT Admin.")
                            }
                        }
                        .addOnFailureListener { error ->
                            auth.signOut()
                            signInAnonymously({}, {})
                            onError(error.localizedMessage ?: "Could not verify admin permission.")
                        }
                }
            }
            .addOnFailureListener { error -> onError(error.localizedMessage ?: "Admin login failed.") }
    }

    fun signOutAdmin(onDone: () -> Unit) {
        auth.signOut()
        signInAnonymously(onReady = { onDone() }, onError = { onDone() })
    }

    // Permanent player accounts. Linking keeps the current anonymous UID, so existing
    // team memberships and join requests remain attached to the same player identity.
    fun isCurrentUserAnonymous(): Boolean = auth.currentUser?.isAnonymous == true
    fun currentUserEmail(): String = auth.currentUser?.email.orEmpty()

    fun linkCurrentAccount(email: String, password: String, onDone: () -> Unit, onError: (String) -> Unit) {
        val user = auth.currentUser
        val normalizedEmail = email.trim().lowercase()
        if (user == null || !user.isAnonymous) { onError("Only a temporary guest account can be linked here."); return }
        if (!android.util.Patterns.EMAIL_ADDRESS.matcher(normalizedEmail).matches()) { onError("Enter a valid email address."); return }
        if (password.length < 6) { onError("Password must be at least 6 characters."); return }
        user.linkWithCredential(EmailAuthProvider.getCredential(normalizedEmail, password))
            .addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not secure this account.") }
    }

    fun signInPlayerAccount(email: String, password: String, onDone: () -> Unit, onError: (String) -> Unit) {
        val normalizedEmail = email.trim().lowercase()
        if (!android.util.Patterns.EMAIL_ADDRESS.matcher(normalizedEmail).matches() || password.isBlank()) {
            onError("Enter your registered email and password."); return
        }
        auth.signInWithEmailAndPassword(normalizedEmail, password)
            .addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Player login failed.") }
    }

    fun sendPlayerPasswordReset(email: String, onDone: () -> Unit, onError: (String) -> Unit) {
        val normalizedEmail = email.trim().lowercase()
        if (!android.util.Patterns.EMAIL_ADDRESS.matcher(normalizedEmail).matches()) {
            onError("Enter the account email address first."); return
        }
        auth.sendPasswordResetEmail(normalizedEmail)
            .addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Password reset email could not be sent.") }
    }

    fun listenPlayers(onData: (List<Player>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        return db.collection("players").addSnapshotListener { snapshot, error ->
            if (error != null) { onError(error.localizedMessage ?: "Players sync failed"); return@addSnapshotListener }
            val rows = snapshot?.documents.orEmpty().mapNotNull { doc ->
                val id = doc.getLong("id") ?: doc.id.toLongOrNull() ?: return@mapNotNull null
                val name = doc.getString("name") ?: return@mapNotNull null
                Player(id, name, doc.getString("number") ?: "", doc.getString("position") ?: "Forward",
                    doc.getString("userId") ?: "", doc.getString("accountType") ?: "GUEST",
                    doc.getString("availabilityStatus") ?: "Available",
                    doc.getString("availabilityNote") ?: "",
                    doc.getString("expectedReturn") ?: "")
            }
            onData(rows)
        }
    }

    fun listenMatches(onData: (List<MatchRecord>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        return db.collection("matches").addSnapshotListener { snapshot, error ->
            if (error != null) { onError(error.localizedMessage ?: "Matches sync failed"); return@addSnapshotListener }
            val rows = snapshot?.documents.orEmpty().mapNotNull { doc ->
                val id = doc.getLong("id") ?: doc.id.toLongOrNull() ?: return@mapNotNull null
                val opponent = doc.getString("opponent") ?: return@mapNotNull null
                MatchRecord(id, opponent, doc.getString("date") ?: "", doc.getString("venue") ?: "",
                    doc.getString("homeAway") ?: "Home", doc.getString("status") ?: "Scheduled")
            }
            onData(rows)
        }
    }

    private fun replaceCollection(
        collection: String,
        rows: List<Map<String, Any>>,
        onDone: () -> Unit,
        onError: (String) -> Unit
    ) {
        if (auth.currentUser == null) { onError("Secure connection is not ready."); return }
        val ref = db.collection(collection)
        ref.get().addOnSuccessListener { snapshot ->
            val incomingIds = rows.mapNotNull { it["id"]?.toString()?.takeIf(String::isNotBlank) }
            if (incomingIds.size != rows.size || incomingIds.distinct().size != incomingIds.size) {
                onError("Every record must have a unique ID.")
                return@addOnSuccessListener
            }
            val removed = snapshot.documents.filterNot { it.id in incomingIds }
            if (removed.size + rows.size > 500) {
                onError("This update exceeds Firestore's 500-write batch limit.")
                return@addOnSuccessListener
            }
            val batch: WriteBatch = db.batch()
            removed.forEach { batch.delete(it.reference) }
            rows.forEach { row ->
                val id = row["id"].toString()
                batch.set(ref.document(id), row)
            }
            batch.commit()
                .addOnSuccessListener { onDone() }
                .addOnFailureListener { error -> onError(error.localizedMessage ?: "Cloud save failed. Check Admin permission.") }
        }.addOnFailureListener { error ->
            onError(error.localizedMessage ?: "Could not load current cloud records.")
        }
    }

    fun replacePlayers(players: List<Player>, onDone: () -> Unit, onError: (String) -> Unit) {
        val registeredIds = players.filter { it.accountType == "REGISTERED" }.map { it.userId.trim().lowercase() }
        if (registeredIds.any { it.isBlank() } || registeredIds.size != registeredIds.distinct().size) {
            onError("Registered Player User IDs must be present and unique.")
            return
        }
        val rows = players.map { p ->
            hashMapOf<String, Any>(
                "id" to p.id, "name" to p.name, "number" to p.number,
                "position" to p.position, "userId" to p.userId,
                "accountType" to p.accountType,
                "availabilityStatus" to p.availabilityStatus,
                "availabilityNote" to p.availabilityNote,
                "expectedReturn" to p.expectedReturn
            )
        }
        replaceCollection("players", rows, onDone, onError)
    }

    fun updatePlayerAvailability(
        playerId: Long,
        status: String,
        note: String,
        expectedReturn: String,
        onDone: () -> Unit,
        onError: (String) -> Unit
    ) {
        if (auth.currentUser == null) {
            onError("Secure admin sign-in is required.")
            return
        }
        if (status !in listOf("Available", "Doubtful", "Injured", "Suspended")
            || note.length > 180 || expectedReturn.length > 30) {
            onError("Availability details are invalid.")
            return
        }
        db.collection("players").document(playerId.toString()).update(mapOf(
            "availabilityStatus" to status,
            "availabilityNote" to note,
            "expectedReturn" to expectedReturn,
            "availabilityUpdatedAt" to FieldValue.serverTimestamp(),
            "availabilityUpdatedBy" to auth.currentUser?.uid.orEmpty()
        )).addOnSuccessListener { onDone() }
            .addOnFailureListener { error ->
                onError(error.localizedMessage ?: "Could not update player availability.")
            }
    }

    fun replaceMatches(matches: List<MatchRecord>, onDone: () -> Unit, onError: (String) -> Unit) {
        val rows = matches.map { m ->
            hashMapOf<String, Any>(
                "id" to m.id, "opponent" to m.opponent, "date" to m.date,
                "venue" to m.venue, "homeAway" to m.homeAway, "status" to m.status
            )
        }
        replaceCollection("matches", rows, onDone, onError)
    }


    // Multi-team platform foundation. A registration request is pending until
    // the platform operator verifies it and provisions the first team admin.
    fun requestTeamRegistration(
        teamName: String, teamLocation: String, adminDisplayName: String,
        onDone: () -> Unit, onError: (String) -> Unit
    ) {
        val uid = auth.currentUser?.uid
        val name = teamName.trim()
        if (uid == null) { onError("Secure connection is not ready."); return }
        if (name.length !in 3..60) { onError("Team name must be 3 to 60 characters."); return }
        if (adminDisplayName.trim().length !in 2..60) { onError("Enter the team admin name."); return }
        val request = hashMapOf(
            "teamName" to name,
            "teamNameLower" to name.lowercase(),
            "location" to teamLocation.trim().take(100),
            "adminDisplayName" to adminDisplayName.trim().take(60),
            "requestedByUid" to uid,
            "status" to "Pending",
            "createdAt" to FieldValue.serverTimestamp()
        )
        db.collection("teamRegistrationRequests").add(request)
            .addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Team registration request failed.") }
    }

    fun listenPublicTeams(
        onData: (List<Map<String, Any>>) -> Unit,
        onError: (String) -> Unit
    ): ListenerRegistration {
        return db.collection("teams").whereEqualTo("status", "Active")
            .addSnapshotListener { snapshot, error ->
                if (error != null) { onError(error.localizedMessage ?: "Team directory unavailable."); return@addSnapshotListener }
                onData(snapshot?.documents.orEmpty().map { doc ->
                    doc.data.orEmpty() + mapOf("teamId" to doc.id)
                })
            }
    }

    fun requestToJoinTeam(
        teamId: String, playerName: String, jerseyNumber: String,
        position: String, onDone: () -> Unit, onError: (String) -> Unit
    ) {
        val uid = auth.currentUser?.uid
        if (uid == null) { onError("Secure connection is not ready."); return }
        if (teamId.isBlank() || playerName.trim().length !in 2..60) {
            onError("Select a team and enter a valid player name."); return
        }
        val request = hashMapOf(
            "teamId" to teamId,
            "userUid" to uid,
            "playerName" to playerName.trim(),
            "jerseyNumber" to jerseyNumber.trim().take(4),
            "position" to position.trim().take(30),
            "status" to "Pending",
            "createdAt" to FieldValue.serverTimestamp()
        )
        val requestRef = db.collection("joinRequests").document("${teamId}_${uid}")
        db.runTransaction { tx ->
            val existing = tx.get(requestRef)
            val previousStatus = existing.getString("status")
            require(!existing.exists() || previousStatus == "Rejected") {
                if (previousStatus == "Approved") "You are already a member of this team."
                else "A join request is already pending for this team."
            }
            if (existing.exists()) tx.update(requestRef, mapOf(
                "playerName" to request["playerName"],
                "jerseyNumber" to request["jerseyNumber"],
                "position" to request["position"],
                "status" to "Pending",
                "createdAt" to FieldValue.serverTimestamp()
            )) else tx.set(requestRef, request)
        }.addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Join request failed.") }
    }


    fun listenMyAdminTeams(onData: (List<Map<String, Any>>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        val uid = auth.currentUser?.uid ?: return db.collection("teamMemberships").whereEqualTo("userUid", "__no_user__")
            .addSnapshotListener { _, error -> if (error != null) onError(error.localizedMessage ?: "Admin teams unavailable") }
        return db.collection("teamMemberships")
            .whereEqualTo("userUid", uid)
            .addSnapshotListener { snapshot, error ->
                if (error != null) { onError(error.localizedMessage ?: "Admin teams unavailable"); return@addSnapshotListener }
                onData(snapshot?.documents.orEmpty().filter { it.getString("role") == "ADMIN" && it.getString("status") == "Active" }.map { it.data.orEmpty() + mapOf("membershipId" to it.id) })
            }
    }

    fun listenPendingJoinRequests(teamId: String, onData: (List<Map<String, Any>>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        return db.collection("joinRequests").whereEqualTo("teamId", teamId)
            .addSnapshotListener { snapshot, error ->
                if (error != null) { onError(error.localizedMessage ?: "Join requests unavailable"); return@addSnapshotListener }
                onData(snapshot?.documents.orEmpty().filter { it.getString("status") == "Pending" }.map { it.data.orEmpty() + mapOf("requestId" to it.id) })
            }
    }

    fun reviewJoinRequest(
        teamId: String, requestId: String, approve: Boolean,
        onDone: () -> Unit, onError: (String) -> Unit
    ) {
        val uid = auth.currentUser?.uid
        if (uid == null) { onError("Secure connection is not ready."); return }
        val requestRef = db.collection("joinRequests").document(requestId)
        val playerRef = db.collection("teams").document(teamId).collection("players").document(requestId)
        db.runTransaction { tx ->
            val request = tx.get(requestRef)
            require(request.getString("teamId") == teamId && request.getString("status") == "Pending") {
                "This request has already been reviewed or belongs to another team."
            }
            require(request.getString("userUid").orEmpty().isNotBlank()) { "Player account is missing." }
            tx.update(requestRef, mapOf(
                "status" to if (approve) "Approved" else "Rejected",
                "reviewedAt" to FieldValue.serverTimestamp(),
                "reviewedByUid" to uid
            ))
            if (approve) {
                val playerUid = request.getString("userUid")!!
                val membershipRef = db.collection("teamMemberships").document("${teamId}_${playerUid}")
                tx.set(membershipRef, mapOf(
                    "teamId" to teamId, "userUid" to playerUid, "role" to "PLAYER",
                    "status" to "Active", "requestId" to requestId,
                    "createdAt" to FieldValue.serverTimestamp()
                ))
                tx.set(playerRef, mapOf(
                    "userUid" to playerUid,
                    "name" to request.getString("playerName").orEmpty(),
                    "jerseyNumber" to request.getString("jerseyNumber").orEmpty(),
                    "position" to request.getString("position").orEmpty(),
                    "visibility" to "PUBLIC",
                    "createdAt" to FieldValue.serverTimestamp()
                ))
            }
        }.addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not review join request.") }
    }


    fun listenTeamPlayers(teamId: String, onData: (List<Map<String, Any>>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        return db.collection("teams").document(teamId).collection("players")
            .addSnapshotListener { snapshot, error ->
                if (error != null) { onError(error.localizedMessage ?: "Squad could not be loaded."); return@addSnapshotListener }
                onData(snapshot?.documents.orEmpty().map { it.data.orEmpty() + mapOf("playerId" to it.id) }
                    .sortedBy { it["jerseyNumber"]?.toString()?.toIntOrNull() ?: 999 })
            }
    }

    fun removeTeamPlayer(teamId: String, playerId: String, playerUid: String, onDone: () -> Unit, onError: (String) -> Unit) {
        if (auth.currentUser == null || teamId.isBlank() || playerId.isBlank() || playerUid.isBlank()) {
            onError("Player or team information is missing."); return
        }
        val batch = db.batch()
        batch.delete(db.collection("teams").document(teamId).collection("players").document(playerId))
        batch.delete(db.collection("teamMemberships").document("${teamId}_${playerUid}"))
        batch.commit().addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not remove player from squad.") }
    }

    fun checkPlatformAdmin(onResult: (Boolean) -> Unit) {
        val user = auth.currentUser
        if (user == null) { onResult(false); return }
        user.getIdToken(true).addOnSuccessListener { token ->
            onResult(token.claims["platformAdmin"] == true)
        }.addOnFailureListener { onResult(false) }
    }

    fun listenPendingTeamRegistrations(onData: (List<Map<String, Any>>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        return db.collection("teamRegistrationRequests").whereEqualTo("status", "Pending")
            .addSnapshotListener { snapshot, error ->
                if (error != null) { onError(error.localizedMessage ?: "Registration requests unavailable."); return@addSnapshotListener }
                onData(snapshot?.documents.orEmpty().map { it.data.orEmpty() + mapOf("requestId" to it.id) })
            }
    }
    fun reviewTeamRegistration(requestId: String, approve: Boolean, onDone: () -> Unit, onError: (String) -> Unit) {
        val reviewerUid = auth.currentUser?.uid
        if (reviewerUid == null) { onError("Secure connection is not ready."); return }
        val requestRef = db.collection("teamRegistrationRequests").document(requestId)
        val newTeamRef = db.collection("teams").document()
        db.runTransaction { tx ->
            val request = tx.get(requestRef)
            require(request.getString("status") == "Pending") { "This request has already been reviewed." }
            if (approve) {
                val teamName = request.getString("teamName").orEmpty()
                val adminUid = request.getString("requestedByUid").orEmpty()
                require(teamName.length in 3..60 && adminUid.isNotBlank()) { "Registration data is incomplete." }
                val membershipRef = db.collection("teamMemberships").document(newTeamRef.id + "_" + adminUid)
                tx.set(newTeamRef, mapOf(
                    "teamName" to teamName,
                    "teamNameLower" to request.getString("teamNameLower").orEmpty(),
                    "location" to request.getString("location").orEmpty(),
                    "status" to "Active",
                    "createdAt" to FieldValue.serverTimestamp(),
                    "createdByUid" to reviewerUid
                ))
                tx.set(membershipRef, mapOf(
                    "teamId" to newTeamRef.id,
                    "userUid" to adminUid,
                    "role" to "ADMIN",
                    "status" to "Active",
                    "createdAt" to FieldValue.serverTimestamp()
                ))
                tx.update(requestRef, mapOf(
                    "status" to "Approved",
                    "reviewedByUid" to reviewerUid,
                    "reviewedAt" to FieldValue.serverTimestamp(),
                    "teamId" to newTeamRef.id
                ))
            } else {
                tx.update(requestRef, mapOf(
                    "status" to "Rejected",
                    "reviewedByUid" to reviewerUid,
                    "reviewedAt" to FieldValue.serverTimestamp()
                ))
            }
        }.addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not review team registration.") }
    }
    fun submitReport(category: String, message: String, onDone: () -> Unit, onError: (String) -> Unit) {
        val uid = auth.currentUser?.uid
        if (uid == null) { onError("Secure connection is not ready. Please try again."); return }
        val report = hashMapOf(
            "category" to category.take(60), "message" to message.trim().take(3000),
            "relatedMatchId" to "", "relatedPlayerId" to "",
            "createdAt" to FieldValue.serverTimestamp(), "status" to "Pending", "reporterUid" to uid
        )
        db.collection("reports").add(report)
            .addOnSuccessListener { onDone() }
            .addOnFailureListener { error -> onError(error.localizedMessage ?: "Report could not be submitted") }
    }

    fun listenReports(
        onData: (List<Map<String, Any>>) -> Unit,
        onError: (String) -> Unit
    ): ListenerRegistration {
        return db.collection("reports")
            .orderBy("createdAt", com.google.firebase.firestore.Query.Direction.DESCENDING)
            .addSnapshotListener { snapshot, error ->
                if (error != null) {
                    onError(error.localizedMessage ?: "Report inbox unavailable.")
                    return@addSnapshotListener
                }
                onData(snapshot?.documents.orEmpty().map { document ->
                    mapOf("id" to document.id) + document.data.orEmpty()
                })
            }
    }

    fun updateReportStatus(
        reportId: String,
        status: String,
        onDone: () -> Unit,
        onError: (String) -> Unit
    ) {
        val uid = auth.currentUser?.uid
        if (uid.isNullOrBlank() || status !in listOf("Reviewed", "Resolved")) {
            onError("Report update is not valid.")
            return
        }
        db.collection("reports").document(reportId).update(mapOf(
            "status" to status,
            "reviewedByUid" to uid,
            "reviewedAt" to FieldValue.serverTimestamp()
        )).addOnSuccessListener { onDone() }
            .addOnFailureListener { error ->
                onError(error.localizedMessage ?: "Could not update report status.")
            }
    }

    fun ensurePlayerRewardWallet(playerId: Long, onError: (String) -> Unit = {}) {
        val uid = auth.currentUser?.uid ?: return
        val ref = db.collection("playerRewards").document(playerId.toString())
        ref.get().addOnSuccessListener { doc ->
            if (!doc.exists()) {
                ref.set(mapOf(
                    "playerId" to playerId,
                    "userUid" to uid,
                    "xp" to 0,
                    "coins" to 0,
                    "originalRating" to 60,
                    "boosterTier" to "NONE",
                    "boosterPercent" to 0,
                    "updatedAt" to FieldValue.serverTimestamp()
                )).addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not initialize player rewards.") }
            } else if (doc.getString("userUid") != uid) {
                onError("This player reward wallet belongs to another account.")
            }
        }.addOnFailureListener { e -> onError(e.localizedMessage ?: "Could not load player reward wallet.") }
    }

    fun listenMyPlayerReward(onData: (PlayerReward?) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        val uid = auth.currentUser?.uid.orEmpty()
        return db.collection("playerRewards").whereEqualTo("userUid", uid)
            .addSnapshotListener { snapshot, error ->
                if (error != null) { onError(error.localizedMessage ?: "Reward wallet sync failed."); return@addSnapshotListener }
                val doc = snapshot?.documents?.firstOrNull()
                onData(doc?.let {
                    PlayerReward(
                        playerId = it.getLong("playerId") ?: it.id.toLongOrNull() ?: 0L,
                        userUid = it.getString("userUid").orEmpty(),
                        xp = (it.getLong("xp") ?: 0L).toInt(),
                        coins = (it.getLong("coins") ?: 0L).toInt(),
                        originalRating = (it.getLong("originalRating") ?: 60L).toInt(),
                        boosterTier = it.getString("boosterTier") ?: "NONE",
                        boosterPercent = (it.getLong("boosterPercent") ?: 0L).toInt()
                    )
                })
            }
    }

    fun listenMyPlayerMatchRatings(onData: (List<PlayerMatchRating>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        val uid = auth.currentUser?.uid.orEmpty()
        return db.collection("playerMatchRatings").whereEqualTo("userUid", uid)
            .addSnapshotListener { snapshot, error ->
                if (error != null) { onError(error.localizedMessage ?: "Rating history sync failed."); return@addSnapshotListener }
                val rows = snapshot?.documents.orEmpty().mapNotNull { doc ->
                    val playerId = doc.getLong("playerId") ?: doc.id.substringBefore("_").toLongOrNull() ?: return@mapNotNull null
                    PlayerMatchRating(
                        matchId = doc.getLong("matchId") ?: doc.id.substringAfter("_", "").toLongOrNull() ?: 0L,
                        playerId = playerId,
                        userUid = doc.getString("userUid").orEmpty(),
                        originalRating = (doc.getLong("originalRating") ?: 0L).toInt(),
                        displayRating = (doc.getLong("displayRating") ?: 0L).toInt(),
                        boosterTier = doc.getString("appliedBoosterTier") ?: "NONE",
                        boosterPercent = (doc.getLong("appliedBoosterPercent") ?: 0L).toInt(),
                        goals = (doc.getLong("goals") ?: 0L).toInt(),
                        assists = (doc.getLong("assists") ?: 0L).toInt(),
                        saves = (doc.getLong("saves") ?: 0L).toInt(),
                        tackles = (doc.getLong("tackles") ?: 0L).toInt(),
                        keyPasses = (doc.getLong("keyPasses") ?: 0L).toInt(),
                        createdAtMillis = doc.getTimestamp("createdAt")?.toDate()?.time ?: 0L
                    )
                }.sortedByDescending { it.createdAtMillis }
                onData(rows)
            }
    }

    fun distributeMatchRewards(
        matchId: Long, players: List<Player>, events: List<MatchEvent>,
        onDone: (String) -> Unit, onError: (String) -> Unit
    ) {
        val user = auth.currentUser
        if (user == null) { onError("Admin session is not active."); return }
        user.getIdToken(true).addOnSuccessListener { token ->
            if (token.claims["admin"] != true && token.claims["platformAdmin"] != true) {
                onError("Only an authorized admin can distribute match rewards.")
                return@addOnSuccessListener
            }
            val matchEvents = events.filter { it.matchId == matchId }
            val eligible = players.filter { p ->
                p.accountType == "REGISTERED" && p.userId.isNotBlank()
                    && matchEvents.any { it.playerName.equals(p.name, true) }
            }
            if (eligible.isEmpty()) {
                onError("No registered players with recorded events were found for this match.")
                return@addOnSuccessListener
            }
            val matchRef = db.collection("matches").document(matchId.toString())
            var index = 0
            var awarded = 0
            var skipped = 0
            var totalXp = 0
            var totalCoins = 0
            fun nextPlayer() {
                if (index >= eligible.size) {
                    onDone("Rewards distributed: $awarded players • $totalXp XP • $totalCoins Coins • $skipped already claimed.")
                    return
                }
                val player = eligible[index++]
                val rows = matchEvents.filter { it.playerName.equals(player.name, true) }
                val goals = rows.count { it.eventType.equals("Goal", true) }
                val assists = rows.count { it.eventType.equals("Assist", true) }
                val saves = rows.count { it.eventType.equals("Save", true) || it.eventType.equals("Super Save", true) }
                val tackles = rows.count { it.eventType.equals("Tackle", true) }
                val keyPasses = rows.count { it.eventType.equals("Key Pass", true) }
                val xp = 20 + goals * 15 + assists * 10 + saves * 5 + tackles * 4 + keyPasses * 4
                val coins = 10 + goals * 10 + assists * 7 + saves * 3 + tackles * 2 + keyPasses * 2
                // Original rating is calculated from match events only. A booster changes
                // the displayed rating for this match, never the underlying career rating.
                val originalRating = (50 + goals * 8 + assists * 5 + saves * 3 + tackles * 2 + keyPasses * 2).coerceIn(0, 100)
                val walletRef = db.collection("playerRewards").document(player.id.toString())
                val claimRef = db.collection("rewardMatchClaims").document("${matchId}_${player.id}")
                val ratingRef = db.collection("playerMatchRatings").document("${matchId}_${player.id}")
                val boosterUseRef = db.collection("matchBoosterUses").document("${matchId}_${player.id}")
                db.runTransaction { tx ->
                    val match = tx.get(matchRef)
                    require(match.getString("status").equals("Completed", true)) {
                        "Match must be completed before rewards can be distributed."
                    }
                    val claim = tx.get(claimRef)
                    if (claim.exists()) return@runTransaction "ALREADY"
                    val wallet = tx.get(walletRef)
                    val tier = if (wallet.exists()) wallet.getString("boosterTier") ?: "NONE" else "NONE"
                    val percent = if (wallet.exists()) (wallet.getLong("boosterPercent") ?: 0L).toInt().coerceIn(0, 10) else 0
                    val appliedPercent = if (tier != "NONE") percent else 0
                    val displayRating = (originalRating * (100 + appliedPercent) / 100).coerceAtMost(100)
                    val stamp = FieldValue.serverTimestamp()
                    if (wallet.exists()) {
                        require(wallet.getString("userUid") == player.userId) {
                            "Player wallet ownership mismatch for ${player.name}."
                        }
                        tx.update(walletRef, mapOf(
                            "xp" to (wallet.getLong("xp") ?: 0L) + xp,
                            "coins" to (wallet.getLong("coins") ?: 0L) + coins,
                            "originalRating" to originalRating,
                            "boosterTier" to "NONE",
                            "boosterPercent" to 0,
                            "updatedAt" to stamp
                        ))
                    } else {
                        tx.set(walletRef, mapOf(
                            "playerId" to player.id, "userUid" to player.userId,
                            "xp" to xp, "coins" to coins, "originalRating" to originalRating,
                            "boosterTier" to "NONE", "boosterPercent" to 0,
                            "updatedAt" to stamp
                        ))
                    }
                    tx.set(ratingRef, mapOf(
                        "matchId" to matchId, "playerId" to player.id, "userUid" to player.userId,
                        "originalRating" to originalRating, "appliedBoosterTier" to tier,
                        "appliedBoosterPercent" to appliedPercent, "displayRating" to displayRating,
                        "goals" to goals, "assists" to assists, "saves" to saves,
                        "tackles" to tackles, "keyPasses" to keyPasses,
                        "createdAt" to stamp
                    ))
                    if (tier != "NONE" && appliedPercent > 0) {
                        tx.set(boosterUseRef, mapOf(
                            "matchId" to matchId, "playerId" to player.id, "userUid" to player.userId,
                            "tier" to tier, "boostPercent" to appliedPercent,
                            "displayRating" to displayRating, "usedAt" to stamp
                        ))
                    }
                    tx.set(claimRef, mapOf(
                        "matchId" to matchId, "playerId" to player.id, "userUid" to player.userId,
                        "xpAwarded" to xp, "coinsAwarded" to coins,
                        "goals" to goals, "assists" to assists, "saves" to saves,
                        "tackles" to tackles, "keyPasses" to keyPasses,
                        "originalRating" to originalRating, "displayRating" to displayRating,
                        "boosterTierUsed" to tier, "boosterPercentUsed" to appliedPercent,
                        "awardedByUid" to user.uid, "awardedAt" to stamp
                    ))
                    "AWARDED"
                }.addOnSuccessListener { result ->
                    if (result == "AWARDED") {
                        awarded++; totalXp += xp; totalCoins += coins
                    } else skipped++
                    nextPlayer()
                }.addOnFailureListener { error ->
                    onError(error.localizedMessage ?: "Could not distribute rewards for ${player.name}. Earlier successful awards are protected against duplication; retry safely.")
                }
            }
            nextPlayer()
        }.addOnFailureListener { error ->
            onError(error.localizedMessage ?: "Could not verify admin permission.")
        }
    }

    fun buyPlayerBooster(playerId: Long, tier: String, onDone: () -> Unit, onError: (String) -> Unit) {
        val uid = auth.currentUser?.uid
        if (uid == null) { onError("Sign in to your player account first."); return }
        val offer = when (tier.uppercase()) {
            "BRONZE" -> 100 to 2
            "SILVER" -> 250 to 5
            "GOLD" -> 450 to 8
            "DIAMOND" -> 700 to 10
            else -> { onError("Unknown booster type."); return }
        }
        val walletRef = db.collection("playerRewards").document(playerId.toString())
        val purchaseRef = db.collection("boosterPurchases").document()
        db.runTransaction { tx ->
            val wallet = tx.get(walletRef)
            require(wallet.getString("userUid") == uid) { "This wallet is not linked to your account." }
            require((wallet.getLong("coins") ?: 0L) >= offer.first) { "Not enough coins for this booster." }
            require((wallet.getString("boosterTier") ?: "NONE") == "NONE") { "Use your active booster before buying another." }
            tx.update(walletRef, mapOf(
                "coins" to (wallet.getLong("coins") ?: 0L) - offer.first,
                "boosterTier" to tier.uppercase(),
                "boosterPercent" to offer.second,
                "updatedAt" to FieldValue.serverTimestamp()
            ))
            tx.set(purchaseRef, mapOf(
                "playerId" to playerId.toString(),
                "userUid" to uid,
                "tier" to tier.uppercase(),
                "cost" to offer.first,
                "boostPercent" to offer.second,
                "createdAt" to FieldValue.serverTimestamp()
            ))
        }.addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Booster purchase failed.") }
    }

}
