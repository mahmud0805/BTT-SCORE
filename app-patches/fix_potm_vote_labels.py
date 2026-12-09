from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text(encoding="utf-8")
old = 'Text("#\\${candidate.number}  \\${candidate.name}  •  \\${candidate.position}")'
new = 'Text("#${candidate.number}  ${candidate.name}  •  ${candidate.position}")'
if old not in s:
    raise SystemExit("Escaped POTM candidate label anchor missing; source may already be fixed.")
s = s.replace(old, new, 1)
main.write_text(s, encoding="utf-8")
print("POTM vote candidate labels now render player number, name, and position.")
