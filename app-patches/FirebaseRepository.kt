package com.bttscore.app

import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.ListenerRegistration
import com.google.firebase.firestore.FieldValue
import com.google.firebase.firestore.WriteBatch

class FirebaseRepository {
    private val auth = FirebaseAuth.getInstance()
    private val db = FirebaseFirestore.getInstance()

    fun signInAnonymously(onReady: (String) -> Unit, onError: (String) -> Unit) {
        val current = auth.currentUser
        if (current != null) { onReady(current.uid); return }
        auth.signInAnonymously()
            .addOnSuccessListener { result -> onReady(result.user?.uid.orEmpty()) }
            .addOnFailureListener { error -> onError(error.localizedMessage ?: "Anonymous sign-in failed") }
    }

    fun signInAdmin(userId: String, password: String, onReady: () -> Unit, onError: (String) -> Unit) {
        if (!userId.trim().equals("bttscore110", ignoreCase = true)) {
            onError("Admin ID is not recognized.")
            return
        }
        if (password.isBlank()) { onError("Enter the admin password."); return }
        auth.signInWithEmailAndPassword("bttscore110@bttscore.app", password)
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

    fun listenPlayers(onData: (List<Player>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        return db.collection("players").addSnapshotListener { snapshot, error ->
            if (error != null) { onError(error.localizedMessage ?: "Players sync failed"); return@addSnapshotListener }
            val rows = snapshot?.documents.orEmpty().mapNotNull { doc ->
                val id = doc.getLong("id") ?: doc.id.toLongOrNull() ?: return@mapNotNull null
                val name = doc.getString("name") ?: return@mapNotNull null
                Player(id, name, doc.getString("number") ?: "", doc.getString("position") ?: "Forward",
                    doc.getString("userId") ?: "", doc.getString("accountType") ?: "GUEST")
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
                "accountType" to p.accountType
            )
        }
        replaceCollection("players", rows, onDone, onError)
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
        db.collection("joinRequests").add(request)
            .addOnSuccessListener { onDone() }
            .addOnFailureListener { e -> onError(e.localizedMessage ?: "Join request failed.") }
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
}
