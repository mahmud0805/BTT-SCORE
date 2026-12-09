from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text()

def replace_once(old, new, label):
    global s
    if old not in s:
        if new in s:
            return
        raise SystemExit("Could not locate " + label)
    s = s.replace(old, new, 1)

replace_once(
    "    var matchEvents by remember { mutableStateOf(loadMatchEvents(context)) }",
    "    var matchEvents by remember { mutableStateOf(loadMatchEvents(context)) }\n    var playerReward by remember { mutableStateOf<PlayerReward?>(null) }\n    var playerRatingHistory by remember { mutableStateOf<List<PlayerMatchRating>>(emptyList()) }\n    var currentUid by remember { mutableStateOf(\"\") }",
    "app state declarations"
)
replace_once(
    "        var eventListener: com.google.firebase.firestore.ListenerRegistration? = null",
    "        var eventListener: com.google.firebase.firestore.ListenerRegistration? = null\n        var rewardListener: com.google.firebase.firestore.ListenerRegistration? = null\n        var ratingHistoryListener: com.google.firebase.firestore.ListenerRegistration? = null",
        var ratingHistoryListener: com.google.firebase.firestore.ListenerRegistration? = null',
    "reward listener declaration"
)
replace_once(
    "                cloudState = \"Cloud connected\"\n                playerListener = firebase.listenPlayers(\n                    onData = { players = it; savePlayers(context, it) },",
    "                cloudState = \"Cloud connected\"\n                currentUid = firebase.currentUserId()\n                rewardListener = firebase.listenMyPlayerReward(\n                    onData = { playerReward = it },\n                    onError = { cloudState = \"Reward wallet sync issue: \" + it }\n                )\n                ratingHistoryListener = firebase.listenMyPlayerMatchRatings(\n                    onData = { playerRatingHistory = it },\n                    onError = { cloudState = \"Rating history sync issue: \" + it }\n                )\n                playerListener = firebase.listenPlayers(\n                    onData = { updated ->\n                        players = updated\n                        savePlayers(context, updated)\n                        val linked = updated.firstOrNull { it.accountType == \"REGISTERED\" && it.userId == currentUid }\n                        if (linked != null) firebase.ensurePlayerRewardWallet(linked.id) { cloudState = \"Reward wallet issue: \" + it }\n                    },",
    "player and reward listeners"
)
replace_once(
    "            eventListener?.remove()",
    "            eventListener?.remove()\n            rewardListener?.remove()\n            ratingHistoryListener?.remove()",
            ratingHistoryListener?.remove()',
    "reward listener cleanup"
)
replace_once(
    "                \"Players\" -> PlayerProfilesScreen(players, matches, matchEvents, Modifier.padding(padding))",
    "                \"Players\" -> PlayerProfilesScreen(\n                    players = players, matches = matches, events = matchEvents,\n                    reward = playerReward, ratingHistory = playerRatingHistory, currentUid = currentUid,\n                    onEnsureWallet = { id -> firebase.ensurePlayerRewardWallet(id) },\n                    onBuyBooster = { id, tier ->\n                        firebase.buyPlayerBooster(id, tier,\n                            onDone = { android.widget.Toast.makeText(context, \"$tier booster purchased.\", android.widget.Toast.LENGTH_SHORT).show() },\n                            onError = { error -> android.widget.Toast.makeText(context, error, android.widget.Toast.LENGTH_LONG).show() }\n                        )\n                    },\n                    modifier = Modifier.padding(padding)\n                )",
                    players = players, matches = matches, events = matchEvents,
                    reward = playerReward, ratingHistory = playerRatingHistory, currentUid = currentUid,
                    onEnsureWallet = { id -> firebase.ensurePlayerRewardWallet(id) },
                    onBuyBooster = { id, tier ->
                        firebase.buyPlayerBooster(id, tier,
                            onDone = { android.widget.Toast.makeText(context, "$tier booster purchased.", android.widget.Toast.LENGTH_SHORT).show() },
                            onError = { error -> android.widget.Toast.makeText(context, error, android.widget.Toast.LENGTH_LONG).show() }
                        )
                    },
                    modifier = Modifier.padding(padding)
                )''',
    "Players route"
)
main.write_text(s)
print("Player reward wallet state, listener, and booster purchase UI connected.")
