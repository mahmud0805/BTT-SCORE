#!/usr/bin/env python3
from pathlib import Path
import sys
p = Path(sys.argv[1]) / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = p.read_text(encoding="utf-8")
old = '''                            if (match.attendance.isNotEmpty()) {
                                Text("Format: \${match.matchFormat}", color = Color(0xFF70C8FF), fontSize = 10.sp)
                                Text("Squad attendance: " + match.attendance.values.count { it == "PRESENT" } + " present / " + match.attendance.size + " marked",
                                    color = Color(0xFF70C8FF), fontSize = 10.sp)
                            }'''
new = '''                            Text("Format: ${match.matchFormat}", color = Color(0xFF70C8FF), fontSize = 10.sp)
                            if (match.attendance.isNotEmpty()) {
                                Text("Squad attendance: " + match.attendance.values.count { it == "PRESENT" } + " present / " + match.attendance.size + " marked",
                                    color = Color(0xFF70C8FF), fontSize = 10.sp)
                            }'''
if old not in s:
    escaped_line = 'Text("Format: \${match.matchFormat}"'
    if escaped_line not in s:
        raise SystemExit("Match format display bug anchor not found")
    s = s.replace(escaped_line, 'Text("Format: ${match.matchFormat}"', 1)
else:
    s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")
print("Fixed literal match-format placeholder and made format visible independently of attendance.")
