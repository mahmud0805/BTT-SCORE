import sys
from pathlib import Path
root = Path(sys.argv[1]) / 'app/src/main/java/com/bttscore/app'
main = root / 'MainActivity.kt'
s = main.read_text()
s=s.replace('private fun AdminPlayerEditor(\n    title: String, initial: Player?, onDismiss: () -> Unit,\n    onConfirm: (String, String, String, String, String, String) -> Unit,', 'private fun AdminPlayerEditor(\n    title: String, initial: Player?, onDismiss: () -> Unit,\n    onConfirm: (String, String, String, String, String) -> Unit,')
s=s.replace('private fun MatchEditor(\n    title: String,\n    initial: MatchRecord?,\n    onDismiss: () -> Unit,\n    onConfirm: (String, String, String, String, String) -> Unit,', 'private fun MatchEditor(\n    title: String,\n    initial: MatchRecord?,\n    onDismiss: () -> Unit,\n    onConfirm: (String, String, String, String, String, String) -> Unit,')
if 'private fun AdminPlayerEditor(\n    title: String, initial: Player?, onDismiss: () -> Unit,\n    onConfirm: (String, String, String, String, String) -> Unit,' not in s: raise SystemExit('AdminPlayerEditor correction failed')
if 'private fun MatchEditor(\n    title: String,\n    initial: MatchRecord?,\n    onDismiss: () -> Unit,\n    onConfirm: (String, String, String, String, String, String) -> Unit,' not in s: raise SystemExit('MatchEditor correction failed')
main.write_text(s)
print('Corrected editor callback signatures.')