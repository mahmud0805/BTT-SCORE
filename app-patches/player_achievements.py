from pathlib import Path
import sys
p=Path(sys.argv[1])/"app/src/main/java/com/bttscore/app/PlayerProfilesScreen.kt"
s=p.read_text(encoding="utf-8")
anchor='''                        Text("RECORDED PERFORMANCE", color = blue, style = MaterialTheme.typography.labelLarge)
'''
insert='''                        Text("RECORDED PERFORMANCE", color = blue, style = MaterialTheme.typography.labelLarge)
                        Text("PLAYER ACHIEVEMENTS", color = blue, style = MaterialTheme.typography.titleSmall)
                        val achievementRows = listOf(
                            "First Appearance" to (appearances >= 1),
                            "Debut Goal" to (goals >= 1),
                            "Hat-trick Hero" to (goals >= 3),
                            "Playmaker" to (assists >= 5),
                            "Veteran" to (appearances >= 25),
                            "Centurion" to (appearances >= 100),
                            "Safe Hands" to (saves >= 10),
                            "Defensive Wall" to (cleanSheets >= 5),
                            "Tackling Machine" to (tackles >= 20)
                        )
                        achievementRows.chunked(3).forEach { group ->
                            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                                group.forEach { (title, unlocked) ->
                                    Card(
                                        modifier = Modifier.weight(1f),
                                        colors = CardDefaults.cardColors(containerColor = if (unlocked) Color(0xFF203A32) else Color(0xFF202A38)),
                                        shape = RoundedCornerShape(10.dp)
                                    ) {
                                        Column(Modifier.fillMaxWidth().padding(8.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                            Text(if (unlocked) "🏅" else "🔒", style = MaterialTheme.typography.titleMedium)
                                            Text(title, color = if (unlocked) Color(0xFF9BE7C0) else Color(0xFF9FB4C9), style = MaterialTheme.typography.labelSmall, textAlign = androidx.compose.ui.text.style.TextAlign.Center)
                                            Text(if (unlocked) "UNLOCKED" else "LOCKED", color = if (unlocked) Color(0xFF9BE7C0) else Color(0xFF8292A5), style = MaterialTheme.typography.labelSmall)
                                        }
                                    }
                                }
                                repeat(3 - group.size) { Spacer(Modifier.weight(1f)) }
                            }
                        }
'''
if anchor not in s: raise SystemExit("achievement insertion anchor missing")
if "PLAYER ACHIEVEMENTS" not in s: s=s.replace(anchor,insert,1)
p.write_text(s,encoding="utf-8")
print("Career-based player achievements added.")
