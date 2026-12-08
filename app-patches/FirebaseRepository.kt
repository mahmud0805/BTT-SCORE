package com.bttscore.app

import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.ListenerRegistration
import com.google.firebase.firestore.FieldValue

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
        if (password.isBlank()) {
            onError("Enter the admin password.")
            return
        }
        auth.signInWithEmailAndPassword("bttscore110@bttscore.app", password)
            .addOnSuccessListener { result ->
                val user = result.user
                if (user == null) {
                    auth.signOut()
                    onError("Admin sign-in failed.")
                } else {
                    user.getIdToken(true)
                        .addOnSuccessListener { token ->
                            if (token.claims["admin"] == true) {
                                onReady()
                            } else {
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
            .addOnFailureListener { error ->
                onError(error.localizedMessage ?: "Admin login failed.")
            }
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