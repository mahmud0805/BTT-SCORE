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

    fun listenPlayers(onData: (List<Player>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        return db.collection("players").addSnapshotListener { snapshot, error ->
            if (error != null) { onError(error.localizedMessage ?: "Players sync failed"); return@addSnapshotListener }
            val rows = snapshot?.documents.orEmpty().mapNotNull { doc ->
                val id = doc.getLong("id") ?: doc.id.toLongOrNull() ?: return@mapNotNull null
                val name = doc.getString("name") ?: return@mapNotNull null
                Player(id, name, doc.getString("number") ?: "", doc.getString("position") ?: "Forward",\n                    doc.getString("userId") ?: "", doc.getString("accountType") ?: "GUEST")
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
            if (rows.isNotEmpty()) onData(rows)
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