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

# A Back press from any secondary tab returns to Home instead of closing the app.
needle = '    var selectedTab by remember { mutableStateOf("Home") }\n'
insert = needle + '\n    BackHandler(enabled = selectedTab != "Home") {\n        selectedTab = "Home"\n    }\n'
if "BackHandler(enabled = selectedTab != \"Home\")" not in s:
    if needle not in s:
        raise SystemExit("Could not find selectedTab state insertion point")
    s = s.replace(needle, insert, 1)

main.write_text(s)
print("Applied Back navigation and system navigation-bar fixes.")
