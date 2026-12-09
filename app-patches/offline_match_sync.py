#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
repo = root / "app/src/main/java/com/bttscore/app/FirebaseRepository.kt"
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
r = repo.read_text(encoding="utf-8")
s = main.read_text(encoding="utf-8")

# Explicitly retain Firestore's on-device cache and offline write queue.
if "FirebaseFirestoreSettings" not in r:
    r = r.replace(
        "import com.google.firebase.firestore.FirebaseFirestore\n",
        "import com.google.firebase.firestore.FirebaseFirestore\nimport com.google.firebase.firestore.FirebaseFirestoreSettings\n"
    )
if "db.firestoreSettings = FirebaseFirestoreSettings.Builder()" not in r:
    r = r.replace(
        "    private val db = FirebaseFirestore.getInstance()\n",
        """    private val db = FirebaseFirestore.getInstance().apply {
        firestoreSettings = FirebaseFirestoreSettings.Builder()
            .setPersistenceEnabled(true)
            .build()
    }
""",
        1
    )

# Direct batched writes avoid the network-dependent read-before-write in replaceCollection.
# Firestore SDK stores these writes locally while offline and forwards them on reconnect.
anchor = "    private fun replaceCollection(\n"
methods = '''    fun queueMatchEvents(
        events: List<MatchEvent>,
        previousEvents: List<MatchEvent>,
        onQueued: () -> Unit,
        onError: (String) -> Unit
    ) {
        if (auth.currentUser == null) { onError("Sign in before recording match events."); return }
        if (events.map { it.id }.distinct().size != events.size) { onError("Duplicate match event ID."); return }
        val writes = events.size + previousEvents.count { old -> events.none { it.id == old.id } }
        if (writes > 500) { onError("This update exceeds Firestore's 500-write limit."); return }
        val ref = db.collection("matchEvents")
        val batch = db.batch()
        events.forEach { event ->
            batch.set(ref.document(event.id.toString()), mapOf(
                "id" to event.id, "matchId" to event.matchId, "playerName" to event.playerName,
                "eventType" to event.eventType, "minute" to event.minute
            ))
        }
        previousEvents.filter { old -> events.none { it.id == old.id } }
            .forEach { batch.delete(ref.document(it.id.toString())) }
        batch.commit().addOnFailureListener { error ->
            onError(error.localizedMessage ?: "Queued match events could not sync.")
        }
        onQueued()
    }

    fun queueMatches(
        matches: List<MatchRecord>,
        previousMatches: List<MatchRecord>,
        onQueued: () -> Unit,
        onError: (String) -> Unit
    ) {
        if (auth.currentUser == null) { onError("Sign in before changing match details."); return }
        if (matches.map { it.id }.distinct().size != matches.size) { onError("Duplicate match ID."); return }
        val writes = matches.size + previousMatches.count { old -> matches.none { it.id == old.id } }
        if (writes > 500) { onError("This update exceeds Firestore's 500-write limit."); return }
        val ref = db.collection("matches")
        val batch = db.batch()
        matches.forEach { m ->
            batch.set(ref.document(m.id.toString()), mapOf(
                "id" to m.id, "opponent" to m.opponent, "date" to m.date,
                "venue" to m.venue, "homeAway" to m.homeAway, "status" to m.status,
                "startingXI" to m.startingXI, "substitutes" to m.substitutes,
                "clockStartedAtMillis" to m.clockStartedAtMillis, "elapsedSeconds" to m.elapsedSeconds,
                "clockState" to m.clockState, "period" to m.period, "substitutionLog" to m.substitutionLog,
                "attendance" to m.attendance
            ))
        }
        previousMatches.filter { old -> matches.none { it.id == old.id } }
            .forEach { batch.delete(ref.document(it.id.toString())) }
        batch.commit().addOnFailureListener { error ->
            onError(error.localizedMessage ?: "Queued match changes could not sync.")
        }
        onQueued()
    }

'''
if anchor in r and "fun queueMatchEvents(" not in r:
    r = r.replace(anchor, methods + anchor, 1)
elif "fun queueMatchEvents(" not in r:
    raise SystemExit("replaceCollection insertion point not found")

# Live score events are saved locally immediately and queued for Firestore synchronization.
old_remove = '''firebase.replaceMatchEvents(updated,
                                    onDone = { onEventsSaved(updated); busy = false; message = "Match event removed." },
                                    onError = { busy = false; message = it })'''
new_remove = '''firebase.queueMatchEvents(updated, events,
                                    onQueued = { onEventsSaved(updated); busy = false; message = "Event saved on device; cloud sync queued." },
                                    onError = { message = "Sync issue: " + it })'''
if old_remove in s: s = s.replace(old_remove, new_remove, 1)
elif "message = \\"Event saved on device; cloud sync queued.\\"" not in s:
    raise SystemExit("event removal cloud save call not found")

old_save = '''firebase.replaceMatchEvents(updated,
                    onDone = {
                        onEventsSaved(updated)
                        busy = false
                        message = if (current == null) "Match event saved to cloud." else "Match event updated."
                        showEventEditor = false
                        editingEvent = null
                    },
                    onError = { busy = false; message = it })'''
new_save = '''firebase.queueMatchEvents(updated, events,
                    onQueued = {
                        onEventsSaved(updated)
                        busy = false
                        message = if (current == null) "Event saved on device; cloud sync queued." else "Event update queued for cloud sync."
                        showEventEditor = false
                        editingEvent = null
                    },
                    onError = { message = "Sync issue: " + it })'''
if old_save in s: s = s.replace(old_save, new_save, 1)
elif "Event update queued for cloud sync." not in s:
    raise SystemExit("event save cloud call not found")

# Match clock, lineup, calendar and attendance updates use the same offline-safe write queue.
s = s.replace("firebase.replaceMatches(updated,", "firebase.queueMatches(updated, matches,",)
s = s.replace(
    "onDone = { onMatchesSaved(updated); busy = false; message = success; eventMatch = changed },\n                                onError = { busy = false; message = it }",
    "onQueued = { onMatchesSaved(updated); busy = false; message = success + \\" (sync queued)\\"; eventMatch = changed },\n                                onError = { message = \\"Sync issue: \\" + it }"
)
s = s.replace(
    "onDone = { onMatchesSaved(updated); busy = false; message = \\"Attendance saved for \\" + selected.opponent + \\".\\"; attendanceMatch = null },\n                    onError = { busy = false; message = it }",
    "onQueued = { onMatchesSaved(updated); busy = false; message = \\"Attendance saved; cloud sync queued.\\"; attendanceMatch = null },\n                    onError = { message = \\"Sync issue: \\" + it }"
)
s = s.replace(
    "onDone = { onMatchesSaved(updated); busy = false; message = \\"Starting XI and substitutes saved.\\"; lineupMatch = null },\n                    onError = { busy = false; message = it }",
    "onQueued = { onMatchesSaved(updated); busy = false; message = \\"Lineup saved; cloud sync queued.\\"; lineupMatch = null },\n                    onError = { message = \\"Sync issue: \\" + it }"
)
# Remaining create/edit/delete match paths have the same callback shape.
s = s.replace(
    "onDone = { onMatchesSaved(updated); busy = false; message = \\"Match saved to cloud.\\"; showAddMatch = false },\n                onError = { busy = false; message = it }",
    "onQueued = { onMatchesSaved(updated); busy = false; message = \\"Match saved; cloud sync queued.\\"; showAddMatch = false },\n                onError = { message = \\"Sync issue: \\" + it }"
)
s = s.replace(
    "onDone = { onMatchesSaved(updated); busy = false; message = \\"Match changes saved.\\"; editingMatch = null },\n                    onError = { busy = false; message = it }",
    "onQueued = { onMatchesSaved(updated); busy = false; message = \\"Match changes queued for cloud sync.\\"; editingMatch = null },\n                    onError = { message = \\"Sync issue: \\" + it }"
)
s = s.replace(
    "onDone = { onMatchesSaved(updated); busy = false; message = \\"Match removed.\\"; editingMatch = null },\n                    onError = { busy = false; message = it }",
    "onQueued = { onMatchesSaved(updated); busy = false; message = \\"Match removal queued for cloud sync.\\"; editingMatch = null },\n                    onError = { message = \\"Sync issue: \\" + it }"
)

# Ensure no callback still passes onDone into the new queue method.
for line_no, line in enumerate(s.splitlines(), 1):
    if "firebase.queueMatches(" in line:
        block = "\\n".join(s.splitlines()[line_no-1:line_no+5])
        if "onQueued" not in block:
            raise SystemExit("Queue match callback conversion incomplete near line " + str(line_no))

repo.write_text(r, encoding="utf-8")
main.write_text(s, encoding="utf-8")
print("Offline match scoring and automatic sync patch applied.")
