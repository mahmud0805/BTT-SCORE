from pathlib import Path
import sys

root = Path(sys.argv[1])
repo = root / "app/src/main/java/com/bttscore/app/FirebaseRepository.kt"
s = repo.read_text(encoding="utf-8")

anchor = '''                val ratingRef = db.collection("playerMatchRatings").document("\${matchId}_\${player.id}")
                db.runTransaction { tx ->'''
replacement = '''                val ratingRef = db.collection("playerMatchRatings").document("\${matchId}_\${player.id}")
                val adjustmentRef = db.collection("matchRewardAdjustments").document()
                db.runTransaction { tx ->'''
if "val adjustmentRef = db.collection(\\"matchRewardAdjustments\\")" not in s:
    if anchor not in s: raise SystemExit("Adjustment history insertion point missing")
    s = s.replace(anchor, replacement, 1)

old = '''                    val xpDelta = expectedXp - oldXp
                    val coinDelta = expectedCoins - oldCoins
                    val currentXp = (wallet.getLong("xp") ?: 0L).toInt()
                    val currentCoins = (wallet.getLong("coins") ?: 0L).toInt()
                    val appliedXpDelta = xpDelta.coerceAtLeast(-currentXp)
                    val appliedCoinDelta = coinDelta.coerceAtLeast(-currentCoins)
                    val newXpBalance = currentXp + appliedXpDelta
                    val newCoinBalance = currentCoins + appliedCoinDelta'''
new = '''                    val xpDelta = expectedXp - oldXp
                    val coinDelta = expectedCoins - oldCoins
                    val pendingXp = (claim.getLong("pendingXpAdjustment") ?: 0L).toInt() + xpDelta
                    val pendingCoins = (claim.getLong("pendingCoinsAdjustment") ?: 0L).toInt() + coinDelta
                    val currentXp = (wallet.getLong("xp") ?: 0L).toInt()
                    val currentCoins = (wallet.getLong("coins") ?: 0L).toInt()
                    val appliedXpDelta = if (pendingXp >= 0) pendingXp else -minOf(currentXp, -pendingXp)
                    val appliedCoinDelta = if (pendingCoins >= 0) pendingCoins else -minOf(currentCoins, -pendingCoins)
                    val remainingXp = pendingXp - appliedXpDelta
                    val remainingCoins = pendingCoins - appliedCoinDelta
                    val newXpBalance = currentXp + appliedXpDelta
                    val newCoinBalance = currentCoins + appliedCoinDelta'''
if old in s: s = s.replace(old, new, 1)
elif "val remainingCoins = pendingCoins - appliedCoinDelta" not in s:
    raise SystemExit("Pending adjustment calculation block missing")

old = '''                    if (xpDelta != 0 || coinDelta != 0 || oldRating != newRating) {
                        tx.update(walletRef, mapOf(
                            "xp" to newXpBalance,
                            "coins" to newCoinBalance,
                            "originalRating" to newRating,
                            "updatedAt" to stamp
                        ))
                        tx.update(claimRef, mapOf(
                            "xpAwarded" to expectedXp, "coinsAwarded" to expectedCoins,
                            "goals" to goals, "assists" to assists, "saves" to saves,
                            "tackles" to tackles, "keyPasses" to keyPasses,
                            "originalRating" to newRating, "displayRating" to displayRating
                        ))
                        tx.update(ratingRef, mapOf(
                            "originalRating" to newRating, "displayRating" to displayRating,
                            "goals" to goals, "assists" to assists, "saves" to saves,
                            "tackles" to tackles, "keyPasses" to keyPasses
                        ))
                        "ADJUSTED:\${xpDelta}:\${coinDelta}:\${coinDelta - appliedCoinDelta}"
                    } else "UNCHANGED"'''
new = '''                    if (xpDelta != 0 || coinDelta != 0 || oldRating != newRating || pendingXp != 0 || pendingCoins != 0) {
                        tx.update(walletRef, mapOf(
                            "xp" to newXpBalance,
                            "coins" to newCoinBalance,
                            "originalRating" to newRating,
                            "updatedAt" to stamp
                        ))
                        tx.update(claimRef, mapOf(
                            "xpAwarded" to expectedXp, "coinsAwarded" to expectedCoins,
                            "pendingXpAdjustment" to remainingXp, "pendingCoinsAdjustment" to remainingCoins,
                            "goals" to goals, "assists" to assists, "saves" to saves,
                            "tackles" to tackles, "keyPasses" to keyPasses,
                            "originalRating" to newRating, "displayRating" to displayRating
                        ))
                        tx.update(ratingRef, mapOf(
                            "originalRating" to newRating, "displayRating" to displayRating,
                            "goals" to goals, "assists" to assists, "saves" to saves,
                            "tackles" to tackles, "keyPasses" to keyPasses
                        ))
                        if (appliedXpDelta != 0 || appliedCoinDelta != 0 || oldRating != newRating) {
                            tx.set(adjustmentRef, mapOf(
                                "matchId" to matchId, "playerId" to player.id, "userUid" to player.userId,
                                "xpDelta" to appliedXpDelta, "coinsDelta" to appliedCoinDelta,
                                "pendingXp" to remainingXp, "pendingCoins" to remainingCoins,
                                "oldRating" to oldRating, "newRating" to newRating,
                                "adjustedByUid" to user.uid, "createdAt" to stamp
                            ))
                        }
                        "ADJUSTED:\${appliedXpDelta}:\${appliedCoinDelta}:\${remainingCoins}"
                    } else "UNCHANGED"'''
if old in s: s = s.replace(old, new, 1)
elif "pendingCoinsAdjustment" not in s:
    raise SystemExit("Reconciliation write block missing")

repo.write_text(s, encoding="utf-8")
print("Pending reward deltas and append-only adjustment history added.")
