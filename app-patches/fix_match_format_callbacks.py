import sys
from pathlib import Path
root = Path(sys.argv[1]) / 'app/src/main/java/com/bttscore/app'
main = root / 'MainActivity.kt'
s = main.read_text()
s=s.replace('private fun AdminPlayerEditor(\n    title: String, initial: Player?, onDismiss: () -> Unit,\n    onConfirm: (String, String, String, String, String, String) -> Unit,', 'private fun AdminPlayerEditor(\n    title: String, initial: Player?, onDismiss: () -> Unit,\n    onConfirm: (String, String, String, String, String) -> Unit,')
s=s.replace('private fun MatchEditor(\n    title: String,\n    initial: MatchRecord?,\n    onDismiss: () -> Unit,\n    onConfirm: (String, String, String, String, String) -> Unit,', 'private fun MatchEditor(\n    title: String,\n    initial: MatchRecord?,\n    onDismiss: () -> Unit,\n    onConfirm: (String, String, String, String, String, String) -> Unit,')
if 'private fun AdminPlayerEditor(\n    title: String, initial: Player?, onDismiss: () -> Unit,\n    onConfirm: (String, String, String, String, String) -> Unit,' not in s: raise SystemExit('AdminPlayerEditor correction failed')
if 'private fun MatchEditor(\n    title: String,\n    initial: MatchRecord?,\n    onDismiss: () -> Unit,\n    onConfirm: (String, String, String, String, String, String) -> Unit,' not in s: raise SystemExit('MatchEditor correction failed')
# Enforce the selected format's starting-player limit.
s=s.replace('    var starters by remember(match.id) { mutableStateOf(match.startingXI.toSet()) }\n    var bench by remember(match.id) { mutableStateOf(match.substitutes.toSet()) }',
'''    val maxStarters = when (match.matchFormat) {
        "5-a-side", "Futsal" -> 5
        "6-a-side" -> 6
        "7-a-side" -> 7
        "8-a-side" -> 8
        "9-a-side" -> 9
        "10-a-side" -> 10
        else -> 11
    }
    var starters by remember(match.id) { mutableStateOf(match.startingXI.take(maxStarters).toSet()) }
    var bench by remember(match.id) { mutableStateOf(match.substitutes.toSet() - starters) }''')
s=s.replace('Text("STARTING XI  •  ${starters.size}/11"', 'Text("STARTING LINEUP  •  ${starters.size}/${maxStarters}"')
s=s.replace('starters.size < 11', 'starters.size < maxStarters')
s=s.replace('Maximum 11 starters.', 'Maximum ${maxStarters} starters for this format.')
main.write_text(s)
print('Corrected callback types and enforced format-specific lineup limits.')