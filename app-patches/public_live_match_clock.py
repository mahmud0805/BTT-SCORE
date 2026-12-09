from pathlib import Path
import sys

p = Path(sys.argv[1]) / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = p.read_text(encoding="utf-8")

anchor = '''        Spacer(Modifier.height(10.dp))
        if (!readOnly) {
'''
replacement = '''        var publicClockNow by remember(match.id, match.clockStartedAtMillis) { mutableLongStateOf(System.currentTimeMillis()) }
        LaunchedEffect(match.id, match.clockState, match.clockStartedAtMillis) {
            while (match.clockState == "RUNNING") {
                publicClockNow = System.currentTimeMillis()
                delay(1000)
            }
        }
        val publicElapsed = match.elapsedSeconds + if (match.clockState == "RUNNING" && match.clockStartedAtMillis > 0L)
            ((publicClockNow - match.clockStartedAtMillis).coerceAtLeast(0L) / 1000L) else 0L
        Card(colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(14.dp)) {
            Column(Modifier.fillMaxWidth().padding(14.dp), horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(match.period.uppercase(), color = ElectricBlue, fontWeight = FontWeight.Bold, fontSize = 11.sp)
                Text(String.format("%02d:%02d", publicElapsed / 60L, publicElapsed % 60L),
                    fontSize = 30.sp, fontWeight = FontWeight.Black)
                Text(when (match.clockState) {
                    "RUNNING" -> "LIVE CLOCK"
                    "PAUSED" -> "CLOCK PAUSED"
                    else -> if (match.status.equals("Completed", true)) "FULL TIME" else "CLOCK NOT STARTED"
                }, color = Color.LightGray, fontSize = 10.sp)
            }
        }
        if (match.substitutionLog.isNotEmpty()) {
            Text("SUBSTITUTIONS", fontWeight = FontWeight.Bold, color = ElectricBlue)
            match.substitutionLog.forEach { entry ->
                val parts = entry.split("|")
                if (parts.size == 3) {
                    val outgoing = players.firstOrNull { it.id == parts[1].toLongOrNull() }?.name ?: "Player"
                    val incoming = players.firstOrNull { it.id == parts[2].toLongOrNull() }?.name ?: "Player"
                    Text("${parts[0]}'  $outgoing → $incoming", color = Color.LightGray, fontSize = 12.sp)
                }
            }
        }
        Spacer(Modifier.height(10.dp))
        if (!readOnly) {
'''
if anchor not in s:
    raise SystemExit("public live match clock insertion anchor missing")
s = s.replace(anchor, replacement, 1)
p.write_text(s, encoding="utf-8")
print("Public live match centre now displays synchronized match clock and substitution timeline.")
