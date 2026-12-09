package com.bttscore.app

/** Automatic match rating. Stored as tenths: 60 = 6.0, 100 = 10.0. */
fun calculateAutomaticPlayerRating(player: Player, playerEvents: List<MatchEvent>, opponentGoals: Int): Int {
    val position = player.position.lowercase()
    val isKeeper = position.contains("goalkeeper") || position == "gk" || position.contains("keeper")
    val isDefender = position.contains("defender") || position == "df" || position.contains("back")
    val isMidfielder = position.contains("midfielder") || position == "mf" || position.contains("midfield")
    var score = 6.0
    playerEvents.forEach { event ->
        val type = event.eventType.trim().lowercase()
        score += when (type) {
            "goal", "penalty goal" -> 1.20
            "assist" -> 0.80
            "key pass" -> 0.25
            "pass", "successful pass" -> 0.01
            "wrong pass" -> -0.12
            "tackle", "interception", "block", "clearance" -> 0.15 * if (isDefender) 1.20 else if (isMidfielder) 1.0 else 0.80
            "save" -> 0.18 * if (isKeeper) 1.25 else 0.50
            "super save" -> 0.50 * if (isKeeper) 1.25 else 0.50
            "red card" -> -1.50
            "yellow card" -> -0.30
            "own goal" -> -1.00
            "shot", "successful dribble" -> 0.05
            "penalty miss" -> -0.35
            else -> 0.0
        }
    }
    if (opponentGoals == 0 && (isKeeper || isDefender)) score += 0.50
    return (score.coerceIn(0.0, 10.0) * 10.0).toInt()
}

fun formatPlayerRating(ratingTenths: Int): String = "%.1f".format(ratingTenths.coerceIn(0, 100) / 10.0)
