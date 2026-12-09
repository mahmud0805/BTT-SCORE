#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text(encoding="utf-8")

changes = [
    (
        '    Column(modifier.fillMaxSize().padding(16.dp)) {\n        Row(\n            modifier = Modifier.fillMaxWidth(),\n            verticalAlignment = Alignment.CenterVertically,\n            horizontalArrangement = Arrangement.SpaceBetween\n        ) {\n            Column {\n                Text("MATCH CENTRE", fontSize = 24.sp, fontWeight = FontWeight.Black)',
        '    Column(modifier.fillMaxSize().background(Ink).padding(horizontal = 16.dp, vertical = 18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n        Row(\n            modifier = Modifier.fillMaxWidth(),\n            verticalAlignment = Alignment.CenterVertically,\n            horizontalArrangement = Arrangement.SpaceBetween\n        ) {\n            Column {\n                Text("MATCH CENTRE", color = Color(0xFF70C8FF), fontSize = 24.sp, fontWeight = FontWeight.Black)'
    ),
    (
        '    Column(modifier.fillMaxSize().padding(16.dp)) {\n        TextButton(onClick = onBack) { Text("‹ Back to Matches") }\n        Text("LIVE MATCH CENTRE", color = ElectricBlue, fontWeight = FontWeight.Bold)',
        '    Column(modifier.fillMaxSize().background(Ink).padding(horizontal = 16.dp, vertical = 18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {\n        TextButton(onClick = onBack) { Text("‹ Back to Matches", color = Color(0xFF70C8FF)) }\n        Text("LIVE MATCH CENTRE", color = Color(0xFF70C8FF), fontWeight = FontWeight.Bold)'
    ),
]
for old, new in changes:
    if old in s:
        s = s.replace(old, new, 1)
    elif new not in s:
        raise SystemExit("Premium match screen anchor missing: " + old[:90])

main.write_text(s, encoding="utf-8")

profiles = root / "app/src/main/java/com/bttscore/app/PlayerProfilesScreen.kt"
p = profiles.read_text(encoding="utf-8")
p = p.replace('val ink = Color(0xFF090D14)', 'val ink = Color(0xFF050B14)')
p = p.replace('val panel = Color(0xFF151D2A)', 'val panel = Color(0xFF14263A)')
p = p.replace('val blue = Color(0xFF70C8FF)', 'val blue = Color(0xFF73C8FF)')
p = p.replace('RoundedCornerShape(14.dp)', 'RoundedCornerShape(17.dp)')
profiles.write_text(p, encoding="utf-8")
print("Premium Match Centre, Live Match Centre and Player Centre styling applied.")
