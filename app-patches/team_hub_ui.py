from pathlib import Path
import sys
root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text()
s = s.replace('listOf("Home", "Matches", "Progress", "Squad", "Report", "Contact", "Settings")',
              'listOf("Home", "Matches", "Progress", "Squad", "Teams", "Report", "Contact", "Settings")', 1)
needle = '                "Progress" -> ProgressScreen(players, matches, matchEvents, Modifier.padding(padding))'
if '"Teams" -> TeamHubScreen' not in s:
    if needle not in s: raise SystemExit("Could not find Progress route in MainActivity.kt")
    s = s.replace(needle, needle + '\n                "Teams" -> TeamHubScreen(firebase, cloudReady, Modifier.padding(padding))', 1)
main.write_text(s)
print("Team Hub navigation and route added.")
