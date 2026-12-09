from pathlib import Path
import sys
p = Path(sys.argv[1]) / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = p.read_text()

old = '    var lineupMatch by remember { mutableStateOf<MatchRecord?>(null) }\n'
new = old + '''    var reports by remember { mutableStateOf<List<Map<String, Any>>>(emptyList()) }
    DisposableEffect(isAdmin) {
        var reportListener: com.google.firebase.firestore.ListenerRegistration? = null
        if (isAdmin) {
            reportListener = firebase.listenReports(
                onData = { reports = it },
                onError = { message = "Report inbox issue: " + it }
            )
        }
        onDispose { reportListener?.remove() }
    }
'''
if 'var reports by remember' not in s:
    if old not in s: raise SystemExit("Admin state insertion marker not found")
    s = s.replace(old, new, 1)

old_tabs = 'listOf("Players", "Matches", "Live Score", "Rewards").forEach { item ->'
new_tabs = 'listOf("Players", "Matches", "Live Score", "Rewards", "Reports").forEach { item ->'
if old_tabs in s: s = s.replace(old_tabs, new_tabs, 1)
elif new_tabs not in s: raise SystemExit("Admin tab marker not found")

old_branch = '''            } else {
                Text("MATCH REWARDS", color = Color(0xFFB7C8D9), fontSize = 12.sp, fontWeight = FontWeight.Bold)
'''
new_branch = '''            } else if (section == "Rewards") {
                Text("MATCH REWARDS", color = Color(0xFFB7C8D9), fontSize = 12.sp, fontWeight = FontWeight.Bold)
'''
if old_branch in s: s = s.replace(old_branch, new_branch, 1)
elif 'section == "Rewards"' not in s: raise SystemExit("Rewards branch marker not found")

old_end = '''                }
            }
            if (message.isNotBlank()) Text(message, color = ElectricBlue, fontSize = 12.sp)
'''
new_end = '''                }
            } else {
                Text("PLAYER REPORT INBOX • " + reports.size, color = Color(0xFFB7C8D9), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                Text("Private reports are visible only to authorized administrators.", color = Color(0xFF9FB4C9), fontSize = 11.sp)
                if (reports.isEmpty()) {
                    Text("No reports have been submitted yet.", color = SoftWhite)
                } else {
                    LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        items(reports, key = { it["id"].toString() }) { report ->
                            val reportId = report["id"].toString()
                            val status = report["status"]?.toString() ?: "Pending"
                            Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)), shape = RoundedCornerShape(14.dp)) {
                                Column(Modifier.fillMaxWidth().padding(12.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                                        Text(report["category"]?.toString() ?: "General", color = SoftWhite, fontWeight = FontWeight.Bold)
                                        Text(status.uppercase(), color = when (status) {
                                            "Resolved" -> Color(0xFF42D392)
                                            "Reviewed" -> Color(0xFF70C8FF)
                                            else -> Color(0xFFFFC857)
                                        }, fontSize = 10.sp, fontWeight = FontWeight.Bold)
                                    }
                                    Text(report["message"]?.toString() ?: "", color = Color(0xFFB7C8D9), fontSize = 12.sp, lineHeight = 17.sp)
                                    Text("Reporter: " + (report["reporterUid"]?.toString() ?: "Unknown"), color = Color(0xFF8299B0), fontSize = 9.sp)
                                    if (status != "Resolved") {
                                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                            if (status != "Reviewed") OutlinedButton(
                                                enabled = !busy,
                                                onClick = {
                                                    busy = true
                                                    firebase.updateReportStatus(reportId, "Reviewed",
                                                        onDone = { busy = false; message = "Report marked as reviewed." },
                                                        onError = { busy = false; message = it })
                                                },
                                                modifier = Modifier.weight(1f)
                                            ) { Text("MARK REVIEWED", fontSize = 10.sp) }
                                            Button(
                                                enabled = !busy,
                                                onClick = {
                                                    busy = true
                                                    firebase.updateReportStatus(reportId, "Resolved",
                                                        onDone = { busy = false; message = "Report resolved." },
                                                        onError = { busy = false; message = it })
                                                },
                                                modifier = Modifier.weight(1f)
                                            ) { Text("RESOLVE", fontSize = 10.sp) }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            if (message.isNotBlank()) Text(message, color = ElectricBlue, fontSize = 12.sp)
'''
if old_end in s: s = s.replace(old_end, new_end, 1)
elif 'PLAYER REPORT INBOX' not in s: raise SystemExit("Admin section end marker not found")

p.write_text(s)
print("Admin report inbox UI patch applied.")
