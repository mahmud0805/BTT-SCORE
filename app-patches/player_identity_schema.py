#!/usr/bin/env python3
"""Add backward-compatible player identity fields and reliable empty cloud snapshots."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text(encoding="utf-8")
old = '''data class Player(
    val id: Long,
    val name: String,
    val number: String,
    val position: String
)'''
new = '''data class Player(
    val id: Long,
    val name: String,
    val number: String,
    val position: String,
    // Non-empty userId links this roster entry to a registered BTT SCORE account.
    // Guest players remain valid and keep their own internal roster id.
    val userId: String = "",
    val accountType: String = "GUEST"
)'''
if old in s:
    s = s.replace(old, new, 1)
elif 'val accountType: String = "GUEST"' not in s:
    raise SystemExit("Player model shape changed; identity migration needs review")

old_load = 'Player(o.getLong("id"), o.getString("name"), o.getString("number"), o.getString("position"))'
new_load = '''Player(
                o.getLong("id"), o.getString("name"), o.getString("number"), o.getString("position"),
                o.optString("userId", ""), o.optString("accountType", "GUEST")
            )'''
if old_load in s:
    s = s.replace(old_load, new_load, 1)
elif 'o.optString("userId", "")' not in s:
    raise SystemExit("Could not locate player local-storage migration point")

old_save = '.put("number", p.number).put("position", p.position))'
new_save = '.put("number", p.number).put("position", p.position)\n            .put("userId", p.userId).put("accountType", p.accountType))'
if old_save in s:
    s = s.replace(old_save, new_save, 1)
elif '.put("accountType", p.accountType)' not in s:
    raise SystemExit("Could not locate player save serialization point")

main.write_text(s, encoding="utf-8")
print("Player identity fields migrated with backward-compatible local storage.")
