from pathlib import Path
import sys
root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text()
old_tabs = 'listOf("Home", "Matches", "Progress", "Squad", "Teams", "Report", "Contact", "Settings")'
new_tabs = 'listOf("Home", "Matches", "Progress", "Squad", "Players", "Teams", "Report", "Contact", "Settings")'
if old_tabs in s:
    s = s.replace(old_tabs, new_tabs, 1)
elif new_tabs not in s:
    raise SystemExit("Could not find bottom navigation tabs")
needle = '                "Progress" -> ProgressScreen(players, matches, matchEvents, Modifier.padding(padding))'
route = '                "Players" -> PlayerProfilesScreen(players, matches, matchEvents, Modifier.padding(padding))'
if '"Players" -> PlayerProfilesScreen' not in s:
    if needle not in s: raise SystemExit("Could not find Progress route in MainActivity.kt")
    s = s.replace(needle, needle + '\n' + route, 1)
if '"Teams" -> TeamHubScreen' not in s:
    if route not in s: raise SystemExit("Could not find Players route")
    s = s.replace(route, route + '\n                "Teams" -> TeamHubScreen(firebase, cloudReady, Modifier.padding(padding))', 1)
main.write_text(s)
print("Player Profiles and Team Hub navigation routes added.")
