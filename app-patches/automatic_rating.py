from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
repo = root / "app/src/main/java/com/bttscore/app/FirebaseRepository.kt"
engine = root / "app/src/main/java/com/bttscore/app/PlayerRatingEngine.kt"
profiles = root / "app/src/main/java/com/bttscore/app/PlayerProfilesScreen.kt"

s = main.read_text(encoding="utf-8")
old_types = '    "Save", "Super Save", "Tackle", "Opponent Goal"\n)'
new_types = '    "Save", "Super Save", "Tackle", "Opponent Goal", "Shot", "Yellow Card",\n    "Red Card", "Own Goal", "Penalty Goal", "Penalty Miss", "Interception",\n    "Block", "Clearance", "Successful Dribble"\n)'
if old_types in s:
    s = s.replace(old_types, new_types, 1)
elif new_types not in s:
    raise SystemExit("Match event type list not found")

needle = '        Text("MATCH EVENTS", fontWeight = FontWeight.Bold)'
replacement = '''        Text("LIVE PLAYER RATINGS", fontWeight = FontWeight.Bold, color = ElectricBlue)
        Text("Automatic • 0.0–10.0 • Position-aware • Updates from match events", color = Color.LightGray, fontSize = 11.sp)
        val opponentGoalsForRating = events.count { it.eventType.equals("Opponent Goal", true) || it.eventType.equals("Own Goal", true) }
        players.map { player ->
            val playerEvents = events.filter { it.playerName.equals(player.name, true) }
            player to calculateAutomaticPlayerRating(player, playerEvents, opponentGoalsForRating)
        }.sortedByDescending { it.second }.take(9).forEach { (player, rating) ->
            Row(Modifier.fillMaxWidth().padding(vertical = 3.dp), verticalAlignment = Alignment.CenterVertically) {
                Text("#${player.number} ${player.name}", Modifier.weight(1f), fontSize = 12.sp)
                Text(formatPlayerRating(rating), color = ElectricBlue, fontWeight = FontWeight.Bold)
            }
        }
        Text("MATCH EVENTS", fontWeight = FontWeight.Bold)'''
if needle in s:
    s = s.replace(needle, replacement, 1)
elif "LIVE PLAYER RATINGS" not in s:
    raise SystemExit("Live match event section not found")
main.write_text(s, encoding="utf-8")

r = repo.read_text(encoding="utf-8")
# Penalty goals must count toward post-match reward statistics exactly like regular goals.
r = r.replace('val goals = rows.count { it.eventType.equals("Goal", true) }', 'val goals = rows.count { it.eventType.equals("Goal", true) || it.eventType.equals("Penalty Goal", true) }')
# Final match rating and rating history use the same automatic 0.0–10.0 engine.
if 'val opponentGoals = matchEvents.count' not in r:
    anchor = '            val matchEvents = events.filter { it.matchId == matchId }'
    if anchor not in r:
        raise SystemExit("Could not find match event list in reward distribution")
    r = r.replace(anchor, anchor + '\n            val opponentGoals = matchEvents.count { it.eventType.equals("Opponent Goal", true) || it.eventType.equals("Own Goal", true) }', 1)
old_rating = '(50 + goals * 8 + assists * 5 + saves * 3 + tackles * 2 + keyPasses * 2).coerceIn(0, 100)'
if old_rating in r:
    r = r.replace(old_rating, 'calculateAutomaticPlayerRating(player, rows, opponentGoals)', 1)
elif 'val originalRating = calculateAutomaticPlayerRating(player, rows, opponentGoals)' not in r:
    raise SystemExit("Could not find legacy rating formula to replace")
repo.write_text(r, encoding="utf-8")

p = profiles.read_text(encoding="utf-8")
p = p.replace('Text("${record.originalRating} → ${record.displayRating}"', 'Text("${formatPlayerRating(record.originalRating)} → ${formatPlayerRating(record.displayRating)}"')
p = p.replace('Text("$dateLabel • Original ${record.originalRating} • Display ${record.displayRating}"', 'Text("$dateLabel • Original ${formatPlayerRating(record.originalRating)} • Display ${formatPlayerRating(record.displayRating)}"')
p = p.replace('ProfileStat("ORIGINAL", reward.originalRating.toString()', 'ProfileStat("ORIGINAL", formatPlayerRating(reward.originalRating)')
p = p.replace('ProfileStat("DISPLAY", displayRating.toString()', 'ProfileStat("DISPLAY", formatPlayerRating(displayRating)')
profiles.write_text(p, encoding="utf-8")
engine.write_text(Path(__file__).with_name("PlayerRatingEngine.kt").read_text(encoding="utf-8"), encoding="utf-8")
print("Automatic position-aware live rating engine applied.")
