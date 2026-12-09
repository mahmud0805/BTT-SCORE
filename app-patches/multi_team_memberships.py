import sys
from pathlib import Path
root=Path(sys.argv[1])
repo=root/'app/src/main/java/com/bttscore/app/FirebaseRepository.kt'
hub=root/'app/src/main/java/com/bttscore/app/TeamHubScreen.kt'
r=repo.read_text()
if 'fun listenMyTeamMemberships' not in r:
    marker='    fun listenPendingJoinRequests(teamId: String, onData: (List<Map<String, Any>>) -> Unit, onError: (String) -> Unit): ListenerRegistration {'
    method='''    fun listenMyTeamMemberships(onData: (List<Map<String, Any>>) -> Unit, onError: (String) -> Unit): ListenerRegistration {
        val uid = auth.currentUser?.uid ?: return db.collection("teamMemberships").whereEqualTo("userUid", "__no_user__")
            .addSnapshotListener { _, error -> if (error != null) onError(error.localizedMessage ?: "Memberships unavailable.") }
        return db.collection("teamMemberships").whereEqualTo("userUid", uid)
            .addSnapshotListener { snapshot, error ->
                if (error != null) { onError(error.localizedMessage ?: "Memberships unavailable."); return@addSnapshotListener }
                val memberships = snapshot?.documents.orEmpty().filter { it.getString("status") == "Active" }
                if (memberships.isEmpty()) { onData(emptyList()); return@addSnapshotListener }
                val results = java.util.Collections.synchronizedList(mutableListOf<Map<String, Any>>())
                var remaining = memberships.size
                memberships.forEach { membership ->
                    val data = membership.data.orEmpty()
                    val teamId = membership.getString("teamId").orEmpty()
                    db.collection("teams").document(teamId).get()
                        .addOnSuccessListener { team ->
                            results.add(data + mapOf(
                                "membershipId" to membership.id,
                                "teamId" to teamId,
                                "teamName" to (team.getString("teamName") ?: "Team"),
                                "teamLocation" to team.getString("location").orEmpty()
                            ))
                            synchronized(results) {
                                remaining--
                                if (remaining == 0) onData(results.toList().sortedBy { it["teamName"].toString().lowercase() })
                            }
                        }
                        .addOnFailureListener { e ->
                            results.add(data + mapOf("membershipId" to membership.id, "teamId" to teamId, "teamName" to "Team"))
                            synchronized(results) {
                                remaining--
                                if (remaining == 0) onData(results.toList())
                            }
                        }
                }
            }
    }

'''
    if marker not in r: raise SystemExit('FirebaseRepository insertion marker missing')
    r=r.replace(marker,method+marker)
    repo.write_text(r)
s=hub.read_text()
s=s.replace('    var adminTeams by remember { mutableStateOf<List<Map<String, Any>>>(emptyList()) }','''    var adminTeams by remember { mutableStateOf<List<Map<String, Any>>>(emptyList()) }
    var myTeams by remember { mutableStateOf<List<Map<String, Any>>>(emptyList()) }''')
s=s.replace('        var adminListener: ListenerRegistration? = null', '''        var adminListener: ListenerRegistration? = null
        var membershipListener: ListenerRegistration? = null''')
s=s.replace('            adminListener = firebase.listenMyAdminTeams({ adminTeams = it }, { status = it })','''            adminListener = firebase.listenMyAdminTeams({ adminTeams = it }, { status = it })
            membershipListener = firebase.listenMyTeamMemberships({ myTeams = it }, { status = it })''')
s=s.replace('onDispose { listener?.remove(); adminListener?.remove(); registrationListener?.remove() }','onDispose { listener?.remove(); adminListener?.remove(); membershipListener?.remove(); registrationListener?.remove() }')
marker='''        if (adminTeams.isNotEmpty()) {
            HorizontalDivider()'''
section='''        if (myTeams.isNotEmpty()) {
            HorizontalDivider()
            Text("MY TEAMS • ${myTeams.size} MEMBERSHIP(S)", style = MaterialTheme.typography.titleLarge)
            myTeams.forEach { membership ->
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(12.dp)) {
                        Text(membership["teamName"]?.toString() ?: "Team", style = MaterialTheme.typography.titleMedium)
                        val role = membership["role"]?.toString() ?: "PLAYER"
                        val teamLocation = membership["teamLocation"]?.toString().orEmpty()
                        Text("Role: $role • $teamLocation")
                    }
                }
            }
        }
'''
if 'MY TEAMS •' not in s:
    if marker not in s: raise SystemExit('TeamHub insertion marker missing')
    s=s.replace(marker,section+marker)
hub.write_text(s)
print('Added live multi-team membership directory to Team Hub.')
