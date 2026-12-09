#!/usr/bin/env python3
"""Replace the overcrowded horizontally-scrolling tab strip with a compact 5-item bar and More menu."""
import sys
from pathlib import Path

root = Path(sys.argv[1])
candidates = list(root.glob("app/src/main/java/**/MainActivity.kt"))
if not candidates:
    raise SystemExit("MainActivity.kt not found")
p = candidates[0]
s = p.read_text()

state = '    var selectedTab by remember { mutableStateOf("Home") }'
if state not in s:
    raise SystemExit("selectedTab state anchor not found")
if 'var showMoreTabs by remember' not in s:
    s = s.replace(state, state + '\n    var showMoreTabs by remember { mutableStateOf(false) }', 1)

old = '''                NavigationBar(containerColor = Panel) {
                    Row(Modifier.horizontalScroll(rememberScrollState())) { listOf("Home", "Notifications", "Account", "Football News", "Team Hub", "Tournaments", "Matches", "Progress", "Squad", "Players", "Report", "Contact", "Settings").forEach { tab ->
                        NavigationBarItem(
                            selected = selectedTab == tab,
                            onClick = { selectedTab = tab },
                            icon = {},
                            label = { Text(tab) }
                        )
                    } }
                }'''
new = '''                NavigationBar(
                    containerColor = Panel,
                    contentColor = SoftWhite,
                    tonalElevation = 12.dp
                ) {
                    val primaryTabs = listOf(
                        Triple("Home", "⌂", "Home"),
                        Triple("Matches", "⚽", "Matches"),
                        Triple("Squad", "♟", "Squad"),
                        Triple("Players", "👤", "Players")
                    )
                    primaryTabs.forEach { (tab, symbol, label) ->
                        NavigationBarItem(
                            selected = selectedTab == tab,
                            onClick = { selectedTab = tab; showMoreTabs = false },
                            icon = { Text(symbol, fontSize = 19.sp) },
                            label = { Text(label, maxLines = 1, fontSize = 10.sp) },
                            alwaysShowLabel = true
                        )
                    }
                    Box(Modifier.weight(1f)) {
                        Row(Modifier.fillMaxWidth()) {
                            NavigationBarItem(
                                selected = selectedTab !in listOf("Home", "Matches", "Squad", "Players"),
                                onClick = { showMoreTabs = true },
                                icon = { Text("•••", fontSize = 18.sp, fontWeight = FontWeight.Bold) },
                                label = { Text("More", maxLines = 1, fontSize = 10.sp) },
                                alwaysShowLabel = true,
                                modifier = Modifier.weight(1f)
                            )
                        }
                        DropdownMenu(
                            expanded = showMoreTabs,
                            onDismissRequest = { showMoreTabs = false },
                            modifier = Modifier.background(Panel)
                        ) {
                            listOf(
                                "Notifications", "Account", "Football News", "Team Hub",
                                "Tournaments", "Progress", "Report", "Contact", "Settings"
                            ).forEach { tab ->
                                DropdownMenuItem(
                                    text = { Text(tab, color = SoftWhite) },
                                    onClick = { selectedTab = tab; showMoreTabs = false }
                                )
                            }
                        }
                    }
                }'''
if old not in s:
    if 'Triple("Home", "⌂", "Home")' in s:
        print("Compact navigation already applied.")
        raise SystemExit(0)
    raise SystemExit("Existing bottom navigation block not found; no changes made")
s = s.replace(old, new, 1)
p.write_text(s)
print("Compact bottom navigation applied.")
