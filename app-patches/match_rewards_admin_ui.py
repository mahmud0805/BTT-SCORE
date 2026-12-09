from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text(encoding="utf-8")

old_tabs = 'listOf("Players", "Matches", "Live Score").forEach { item ->'
new_tabs = 'listOf("Players", "Matches", "Live Score", "Rewards").forEach { item ->'
if old_tabs not in s:
    if new_tabs not in s: raise SystemExit("Admin section tabs not found")
else:
    s = s.replace(old_tabs, new_tabs, 1)

old_branch = '''            } else {
                Text("ADMIN LIVE MATCH CONTROL",'''
new_branch = '''            } else if (section == "Live Score") {
                Text("ADMIN LIVE MATCH CONTROL",'''
if old_branch not in s:
    if 'else if (section == "Live Score")' not in s:
        raise SystemExit("Live Score branch not found")
else:
    s = s.replace(old_branch, new_branch, 1)

needle = '''            }
            if (message.isNotBlank()) Text(message, color = ElectricBlue, fontSize = 12.sp)
        }
    }

    eventMatch?.let'''
replacement = '''            } else {
                Text("MATCH REWARDS", color = Color(0xFFB7C8D9), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                Text("Distribute once after a match is marked Completed. Only registered players with recorded match events qualify.", color = Color(0xFF9FB4C9), fontSize = 11.sp)
                Text("Base: 20 XP + 10 Coins • Goal: +15 XP/+10 Coins • Assist: +10/+7 • Save: +5/+3 • Tackle or Key Pass: +4/+2", color = Color(0xFF70C8FF), fontSize = 11.sp)
                val completed = matches.filter { it.status.equals("Completed", true) }
                if (completed.isEmpty()) Text("No completed matches yet.", color = SoftWhite)
                LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(completed, key = { it.id }) { match ->
                        val matchRows = events.filter { it.matchId == match.id }
                        val eligibleCount = players.count { p ->
                            p.accountType == "REGISTERED" && p.userId.isNotBlank() &&
                                matchRows.any { it.playerName.equals(p.name, true) }
                        }
                        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)), shape = RoundedCornerShape(14.dp)) {
                            Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text("BTT vs " + match.opponent, color = SoftWhite, fontWeight = FontWeight.Bold)
                                Text(match.date + " • " + eligibleCount + " eligible registered players • " + matchRows.size + " events", color = Color(0xFF9FB4C9), fontSize = 11.sp)
                                Button(
                                    onClick = {
                                        busy = true
                                        message = "Distributing rewards for " + match.opponent + "…"
                                        firebase.distributeMatchRewards(match.id, players, events,
                                            onDone = { result -> busy = false; message = result },
                                            onError = { error -> busy = false; message = error }
                                        )
                                    },
                                    enabled = !busy && eligibleCount > 0 && matchRows.isNotEmpty(),
                                    modifier = Modifier.fillMaxWidth()
                                ) { Text(if (busy) "PROCESSING…" else "DISTRIBUTE MATCH REWARDS") }
                            }
                        }
                    }
                }
            }
            if (message.isNotBlank()) Text(message, color = ElectricBlue, fontSize = 12.sp)
        }
    }

    eventMatch?.let'''
if needle not in s: raise SystemExit("Admin section closing insertion point not found")
s = s.replace(needle, replacement, 1)
main.write_text(s, encoding="utf-8")
print("Admin Rewards tab added with completed-match distribution controls.")
