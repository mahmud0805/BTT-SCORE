from pathlib import Path
import sys
p=Path(sys.argv[1])/"app/src/main/java/com/bttscore/app/PlayerProfilesScreen.kt"
s=p.read_text(encoding="utf-8")
old='''            val matchesPlayed = rows.map { it.matchId }.distinct().size
'''
new='''            val eventMatchIds = rows.map { it.matchId }.toSet()
            val lineupMatchIds = matches.filter { player.id in it.startingXI || player.id in it.substitutes }.map { it.id }.toSet()
            val matchesPlayed = (eventMatchIds + lineupMatchIds).size
'''
if old not in s: raise SystemExit("player list appearance anchor missing")
s=s.replace(old,new,1)
s=s.replace('''Text("\${matchesPlayed} match events • \${goals} goals • \${assists} assists", color = blue, style = MaterialTheme.typography.bodySmall)''','''Text("\${matchesPlayed} appearances • \${goals} goals • \${assists} assists", color = blue, style = MaterialTheme.typography.bodySmall)''',1)
old='''            val matchIds = rows.map { it.matchId }.distinct()
            val appearances = matchIds.size
            val goals = rows.count { it.eventType.equals("Goal", true) }
            val assists = rows.count { it.eventType.equals("Assist", true) }
            val saves = rows.count { it.eventType.equals("Save", true) || it.eventType.equals("Super Save", true) }
            val tackles = rows.count { it.eventType.equals("Tackle", true) }
            val keyPasses = rows.count { it.eventType.equals("Key Pass", true) }
            val completedMatches = matches.filter { it.id in matchIds && it.status.equals("Completed", true) }
'''
new='''            val eventMatchIds = rows.map { it.matchId }.toSet()
            val lineupMatchIds = matches.filter { player.id in it.startingXI || player.id in it.substitutes }.map { it.id }.toSet()
            val matchIds = eventMatchIds + lineupMatchIds
            val appearances = matchIds.size
            val goals = rows.count { it.eventType.equals("Goal", true) || it.eventType.equals("Penalty Goal", true) }
            val assists = rows.count { it.eventType.equals("Assist", true) }
            val saves = rows.count { it.eventType.equals("Save", true) || it.eventType.equals("Super Save", true) }
            val tackles = rows.count { it.eventType.equals("Tackle", true) }
            val keyPasses = rows.count { it.eventType.equals("Key Pass", true) }
            val yellowCards = rows.count { it.eventType.equals("Yellow Card", true) }
            val redCards = rows.count { it.eventType.equals("Red Card", true) }
            val cleanSheets = if (player.position.contains("Goalkeeper", true) || player.position.contains("Defender", true)) {
                matches.count { match ->
                    match.id in matchIds && match.status.equals("Completed", true) &&
                        events.none { it.matchId == match.id && (it.eventType.equals("Opponent Goal", true) || it.eventType.equals("Own Goal", true)) }
                }
            } else 0
            val interceptions = rows.count { it.eventType.equals("Interception", true) }
            val blocks = rows.count { it.eventType.equals("Block", true) }
            val clearances = rows.count { it.eventType.equals("Clearance", true) }
            val shots = rows.count { it.eventType.equals("Shot", true) }
            val dribbles = rows.count { it.eventType.equals("Successful Dribble", true) }
            val completedMatches = matches.filter { it.id in matchIds && it.status.equals("Completed", true) }
'''
if old not in s: raise SystemExit("career calculations anchor missing")
s=s.replace(old,new,1)
old='''                            ProfileStat("MATCHES WITH EVENTS", appearances.toString(), Modifier.weight(1f))
'''
new='''                            ProfileStat("APPEARANCES", appearances.toString(), Modifier.weight(1f))
'''
if old not in s: raise SystemExit("appearance label anchor missing")
s=s.replace(old,new,1)
old='''                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            ProfileStat("SAVES", saves.toString(), Modifier.weight(1f))
                            ProfileStat("TACKLES", tackles.toString(), Modifier.weight(1f))
                            ProfileStat("KEY PASSES", keyPasses.toString(), Modifier.weight(1f))
                        }

'''
new='''                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            ProfileStat("SAVES", saves.toString(), Modifier.weight(1f))
                            ProfileStat("TACKLES", tackles.toString(), Modifier.weight(1f))
                            ProfileStat("KEY PASSES", keyPasses.toString(), Modifier.weight(1f))
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            ProfileStat("CLEAN SHEETS", cleanSheets.toString(), Modifier.weight(1f))
                            ProfileStat("INTERCEPTIONS", interceptions.toString(), Modifier.weight(1f))
                            ProfileStat("BLOCKS", blocks.toString(), Modifier.weight(1f))
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            ProfileStat("CLEARANCES", clearances.toString(), Modifier.weight(1f))
                            ProfileStat("SHOTS", shots.toString(), Modifier.weight(1f))
                            ProfileStat("DRIBBLES", dribbles.toString(), Modifier.weight(1f))
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            ProfileStat("YELLOW", yellowCards.toString(), Modifier.weight(1f))
                            ProfileStat("RED", redCards.toString(), Modifier.weight(1f))
                            ProfileStat("COMPLETED", completedMatches.size.toString(), Modifier.weight(1f))
                        }

'''
if old not in s: raise SystemExit("career UI stats anchor missing")
s=s.replace(old,new,1)
old='''                        if (rows.isEmpty()) Text("No match events recorded for this player yet.", color = Color(0xFFB7C8D9))
                        rows.groupBy { it.matchId }.toSortedMap().forEach { (matchId, matchRows) ->
                            val match = matches.firstOrNull { it.id == matchId }
                            Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                Text("vs \${match?.opponent ?: "Match #$matchId"} • \${match?.date ?: ""}", color = white)
                                Text(matchRows.joinToString("  •  ") { "\${it.eventType} \${it.minute}".trim() }, color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                            }
                            HorizontalDivider(color = Color(0xFF263548))
                        }
'''
new='''                        val careerMatchIds = matchIds.sortedDescending()
                        if (careerMatchIds.isEmpty()) Text("No appearances or match events recorded for this player yet.", color = Color(0xFFB7C8D9))
                        careerMatchIds.forEach { matchId ->
                            val match = matches.firstOrNull { it.id == matchId }
                            val matchRows = rows.filter { it.matchId == matchId }
                            Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                Text("vs \${match?.opponent ?: "Match #$matchId"} • \${match?.date ?: ""}", color = white)
                                Text(if (matchRows.isEmpty()) "Appearance recorded • No individual events" else matchRows.joinToString("  •  ") { "\${it.eventType} \${it.minute}".trim() }, color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                            }
                            HorizontalDivider(color = Color(0xFF263548))
                        }
'''
if old not in s: raise SystemExit("career match history anchor missing")
s=s.replace(old,new,1)
s=s.replace('''Match statistics reflect recorded events; they do not confirm official attendance. XP, coins and booster rating are shown for the linked registered account. Awards and transfer history are not connected yet.''','''Appearances are counted from saved starting XI, substitutes and recorded events. Clean sheets are counted for goalkeepers and defenders in completed matches with no opponent-goal events. Career statistics depend on accurate match records.''',1)
p.write_text(s,encoding="utf-8")
print("Career appearance, defensive, discipline and match-history stats added.")
