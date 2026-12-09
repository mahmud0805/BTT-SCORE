#!/usr/bin/env python3
from pathlib import Path
import sys
p = Path(sys.argv[1]) / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = p.read_text(encoding="utf-8")
repls = [
    ('matchEvents.count { it.eventType == "Goal" }',
     'matchEvents.count { it.eventType == "Goal" || it.eventType == "Penalty Goal" }'),
    ('matchEvents.count { it.eventType == "Opponent Goal" }',
     'matchEvents.count { it.eventType == "Opponent Goal" || it.eventType == "Own Goal" }'),
    ('selectedEvents.count { it.eventType == "Goal" }',
     'selectedEvents.count { it.eventType == "Goal" || it.eventType == "Penalty Goal" }'),
    ('selectedEvents.count { it.eventType == "Opponent Goal" }',
     'selectedEvents.count { it.eventType == "Opponent Goal" || it.eventType == "Own Goal" }'),
    ('events.count { it.eventType == "Goal" || it.eventType == "Penalty Goal" }',
     'events.count { it.eventType == "Goal" || it.eventType == "Penalty Goal" }'),
    ('events.count { it.eventType == "Opponent Goal" }',
     'events.count { it.eventType == "Opponent Goal" || it.eventType == "Own Goal" }'),
    ('rows.count { it.eventType == "Goal" }',
     'rows.count { it.eventType == "Goal" || it.eventType == "Penalty Goal" }'),
    ('rows.count { it.eventType == "Opponent Goal" }',
     'rows.count { it.eventType == "Opponent Goal" || it.eventType == "Own Goal" }'),
]
for old, new in repls:
    if old != new:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
print("Unified score calculations: penalty goals count for BTT; own goals count for opponent.")
