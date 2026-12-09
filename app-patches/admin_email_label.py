#!/usr/bin/env python3
from pathlib import Path
import sys

main = Path(sys.argv[1]) / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text(encoding="utf-8")
old = 'label = { Text("Admin ID") }'
new = 'label = { Text("Admin Email / Legacy ID") }'
if old in s:
    s = s.replace(old, new, 1)
elif new not in s:
    raise SystemExit("Admin login field label anchor not found")
guidance = 'Use either authorized admin email; legacy ID bttscore110 is also supported. Firebase admin=true claim is mandatory.'
if guidance not in s:
    anchor = 'Text("Only the Firebase account carrying the admin=true custom claim can manage team data."'
    if anchor in s:
        s = s.replace(anchor, 'Text("' + guidance + '", color = Color(0xFFB7C8D9), fontSize = 11.sp, lineHeight = 16.sp)\n                    ' + anchor, 1)
    else:
        footer = 'Text("Do not share your admin password. Login is validated by Firebase custom claims and Firestore security rules."'
        if footer in s:
            s = s.replace(footer, 'Text("' + guidance + '", color = Color(0xFF8299B0), fontSize = 11.sp, lineHeight = 16.sp)\n            ' + footer, 1)
        else:
            raise SystemExit("Admin login guidance insertion point not found")
main.write_text(s, encoding="utf-8")
print("Clarified multi-admin email login.")
