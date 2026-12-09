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
    """    var matchEvents by remember { mutableStateOf(loadMatchEvents(context)) }""",
    """    var matchEvents by remember { mutableStateOf(loadMatchEvents(context)) }
    var playerReward by remember { mutableStateOf<PlayerReward?>(null) }
    var playerRatingHistory by remember { mutableStateOf<List<PlayerMatchRating>>(emptyList()) }
    var currentUid by remember { mutableStateOf("") }""",
    "app state declarations"
)
replace_once(
    """        var eventListener: com.google.firebase.firestore.ListenerRegistration? = null""",
    """        var eventListener: com.google.firebase.firestore.ListenerRegistration? = null
        var rewardListener: com.google.firebase.firestore.ListenerRegistration? = null
        var ratingHistoryListener: com.google.firebase.firestore.ListenerRegistration? = null""",
    "reward listener declaration"
)
replace_once(
    """                cloudState = "Cloud connected"
                playerListener = firebase.listenPlayers(
                    onData = { players = it; savePlayers(context, it) },""",
    """                cloudState = "Cloud connected"
                currentUid = firebase.currentUserId()
                rewardListener = firebase.listenMyPlayerReward(
                    onData = { playerReward = it },
                    onError = { cloudState = "Reward wallet sync issue: " + it }
                )
                ratingHistoryListener = firebase.listenMyPlayerMatchRatings(
                    onData = { playerRatingHistory = it },
                    onError = { cloudState = "Rating history sync issue: " + it }
                )
                playerListener = firebase.listenPlayers(
                    onData = { updated ->
                        players = updated
                        savePlayers(context, updated)
                        val linked = updated.firstOrNull { it.accountType == "REGISTERED" && it.userId == currentUid }
                        if (linked != null) firebase.ensurePlayerRewardWallet(linked.id) { cloudState = "Reward wallet issue: " + it }
                    },""",
    "player and reward listeners"
)
replace_once(
    """            eventListener?.remove()""",
    """            eventListener?.remove()
            rewardListener?.remove()
            ratingHistoryListener?.remove()""",
    "reward listener cleanup"
)
replace_once(
    """                "Players" -> PlayerProfilesScreen(players, matches, matchEvents, Modifier.padding(padding))""",
    """                "Players" -> PlayerProfilesScreen(
                    firebase = firebase,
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
                )""",
    "Players route"
)
main.write_text(s)
print("Player reward wallet and match rating history listeners connected.")
