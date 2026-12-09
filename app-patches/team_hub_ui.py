from pathlib import Path
import re
import sys
root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text()
# Earlier patches may already have added other tabs, so match the current tab list flexibly.
pattern = r'listOf\("Home",.*?\)\.forEach \{ tab ->'
m = re.search(pattern, s)
if not m:
    raise SystemExit("Could not locate bottom navigation tab list")
tabs = m.group(0)
if '"Players"' not in tabs:
    if '"Squad"' in tabs:
        tabs = tabs.replace('"Squad",', '"Squad", "Players",', 1)
    else:
        tabs = tabs.replace('"Teams",', '"Players", "Teams",', 1)
if '"Team Hub"' not in tabs:
    tabs = tabs.replace('"Home",', '"Home", "Team Hub",', 1)
s = s[:m.start()] + tabs + s[m.end():]
needle = '                "Progress" -> ProgressScreen(players, matches, matchEvents, Modifier.padding(padding))'
routes = [
    '                "Players" -> PlayerProfilesScreen(players, matches, matchEvents, Modifier.padding(padding))',
    '                "Team Hub" -> TeamHubScreen(firebase, cloudReady, Modifier.padding(padding))'
]
for route in routes:
    if route not in s:
        if needle not in s: raise SystemExit("Could not find Progress route in MainActivity.kt")
        s = s.replace(needle, needle + '\n' + route, 1)
main.write_text(s)
print("Player Profiles and Team Hub navigation routes added.")
