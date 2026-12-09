#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
base = root / "app/src/main/java/com/bttscore/app"

targets = {
    "TeamHubScreen.kt": [
        ('Column(modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {',
         'Column(modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).padding(horizontal = 16.dp, vertical = 18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {'),
        ('Text("TEAM HUB", style = MaterialTheme.typography.headlineMedium)',
         'Text("TEAM HUB", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.headlineMedium)'),
    ],
    "TournamentScreen.kt": [
        ('Column(modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {',
         'Column(modifier.fillMaxSize().background(MaterialTheme.colorScheme.background).padding(horizontal = 16.dp, vertical = 18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {'),
        ('Text("TOURNAMENTS", style = MaterialTheme.typography.headlineMedium)',
         'Text("TOURNAMENTS", color = MaterialTheme.colorScheme.primary, style = MaterialTheme.typography.headlineMedium)'),
    ],
}
for filename, replacements in targets.items():
    path = base / filename
    source = path.read_text(encoding="utf-8")
    for old, new in replacements:
        if old not in source:
            if new in source:
                continue
            raise SystemExit(f"{filename}: expected UI anchor missing: {old}")
        source = source.replace(old, new, 1)
    if "import androidx.compose.foundation.background" not in source:
        source = source.replace("import androidx.compose.foundation.layout.*",
                                "import androidx.compose.foundation.background\nimport androidx.compose.foundation.layout.*", 1)
    path.write_text(source, encoding="utf-8")
print("Premium dark backgrounds applied to Team Hub and Tournament screens.")
