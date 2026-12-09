#!/usr/bin/env python3
"""Apply app-wide Back navigation and Android system-bar color fixes."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = main.read_text()

# BackHandler import
if "import androidx.activity.compose.BackHandler" not in s:
    marker = "import androidx.activity.ComponentActivity"
    if marker not in s:
        raise SystemExit("Could not find ComponentActivity import")
    s = s.replace(marker, marker + "\nimport androidx.activity.compose.BackHandler", 1)

# Set system bar colors before Compose content is created.
needle = "        super.onCreate(savedInstanceState)\n"
insert = """        super.onCreate(savedInstanceState)
        // Keep Android's system navigation area in the app's dark navy palette.
        window.statusBarColor = android.graphics.Color.rgb(9, 13, 20)
        window.navigationBarColor = android.graphics.Color.rgb(21, 29, 42)
        // Android 15 enforces edge-to-edge for target SDK 35; paint the window behind
        // the transparent gesture-navigation region so it never falls back to black.
        val systemNavBackground = android.graphics.Color.rgb(21, 29, 42)
        window.setBackgroundDrawable(android.graphics.drawable.ColorDrawable(systemNavBackground))
        window.decorView.setBackgroundColor(systemNavBackground)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            window.isStatusBarContrastEnforced = false
            window.isNavigationBarContrastEnforced = false
        }
        window.decorView.systemUiVisibility = 0
"""
if "window.navigationBarColor = android.graphics.Color.rgb(21, 29, 42)" not in s:
    if needle not in s:
        raise SystemExit("Could not find MainActivity onCreate insertion point")
    s = s.replace(needle, insert, 1)

# Back always has a deliberate destination: secondary tabs return Home; Home asks before exit.
needle = '    var selectedTab by remember { mutableStateOf("Home") }\n'
insert = needle + '    var showExitConfirmation by remember { mutableStateOf(false) }\n\n    BackHandler(enabled = true) {\n        if (selectedTab != "Home") selectedTab = "Home" else showExitConfirmation = true\n    }\n'
if "BackHandler(enabled = true)" not in s:
    if needle not in s:
        raise SystemExit("Could not find selectedTab state insertion point")
    s = s.replace(needle, insert, 1)

# Ask before leaving the Home screen; avoid accidental app closure on Back.
needle = '        ) { padding ->\n            when (selectedTab) {\n'
insert = '        ) { padding ->\n            when (selectedTab) {\n'
# Dialog is appended after Scaffold so it is available over every tab.
needle_end = '    }\n}\n\n'
# Insert once at the end of BttScoreApp, immediately before its closing brace.
marker = '                )\n            }\n        }\n    }\n}\n'
replacement = '                )\n            }\n        }\n        if (showExitConfirmation) {\n            AlertDialog(\n                onDismissRequest = { showExitConfirmation = false },\n                title = { Text("Exit BTT SCORE?") },\n                text = { Text("Do you want to close the app?") },\n                confirmButton = { TextButton(onClick = { showExitConfirmation = false; (context as? android.app.Activity)?.finish() }) { Text("EXIT") } },\n                dismissButton = { TextButton(onClick = { showExitConfirmation = false }) { Text("CANCEL") } }\n            )\n        }\n    }\n}\n'
if "Exit BTT SCORE?" not in s:
    if marker not in s:
        raise SystemExit("Could not find BttScoreApp end insertion point")
    s = s.replace(marker, replacement, 1)

main.write_text(s)
print("Applied Back navigation and system navigation-bar fixes.")
