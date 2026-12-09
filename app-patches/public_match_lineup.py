from pathlib import Path
import sys

p = Path(sys.argv[1]) / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = p.read_text(encoding="utf-8")
if "STARTING XI" in s and "MATCH SQUAD" in s:
    print("Public match lineup already present.")
    raise SystemExit(0)

anchor = '''        if (match.substitutionLog.isNotEmpty()) {
'''
replacement = '''        if (match.startingXI.isNotEmpty() || match.substitutes.isNotEmpty()) {
            Card(colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(16.dp)) {
                Column(Modifier.fillMaxWidth().padding(14.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                    Text("MATCH SQUAD", color = ElectricBlue, fontWeight = FontWeight.Bold)
                    if (match.startingXI.isNotEmpty()) {
                        Text("STARTING XI", color = Color.LightGray, fontWeight = FontWeight.SemiBold, fontSize = 11.sp)
                        match.startingXI.forEachIndexed { index, playerId ->
                            val player = players.firstOrNull { it.id == playerId }
                            if (player != null) {
                                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                                    Text("${index + 1}.  #${player.number} ${player.name}", color = Color.White, fontSize = 13.sp)
                                    Text(player.position, color = Color.LightGray, fontSize = 11.sp)
                                }
                            }
                        }
                    }
                    if (match.substitutes.isNotEmpty()) {
                        HorizontalDivider(color = Color(0xFF334155))
                        Text("SUBSTITUTES", color = Color.LightGray, fontWeight = FontWeight.SemiBold, fontSize = 11.sp)
                        match.substitutes.forEach { playerId ->
                            val player = players.firstOrNull { it.id == playerId }
                            if (player != null) {
                                Text("#${player.number} ${player.name} • ${player.position}", color = Color.White, fontSize = 13.sp)
                            }
                        }
                    }
                }
            }
        }
        if (match.substitutionLog.isNotEmpty()) {
'''
if anchor not in s:
    raise SystemExit("public lineup insertion anchor missing")
s = s.replace(anchor, replacement, 1)
p.write_text(s, encoding="utf-8")
print("Public live match centre now displays the saved starting XI and substitutes.")
