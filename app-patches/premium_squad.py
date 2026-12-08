#!/usr/bin/env python3
"""Premium squad and player profile screen refresh."""
from pathlib import Path
import sys

source = Path(sys.argv[1]) / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = source.read_text()
start = s.index("@Composable\nprivate fun SquadScreen(")
end = s.index("@Composable\nprivate fun PlayerEditor(", start)
replacement = r'''@Composable
private fun SquadScreen(players: List<Player>, readOnly: Boolean, onSave: (List<Player>) -> Unit, modifier: Modifier = Modifier) {
    var editing by remember { mutableStateOf<Player?>(null) }
    var selectedPlayer by remember { mutableStateOf<Player?>(null) }
    var showAdd by remember { mutableStateOf(false) }
    var search by remember { mutableStateOf("") }
    var selectedPosition by remember { mutableStateOf("All") }
    val positions = listOf("All", "Goalkeeper", "Defender", "Midfielder", "Forward")
    val visible = players.filter {
        (it.name.contains(search, true) || it.number.contains(search)) &&
            (selectedPosition == "All" || it.position.equals(selectedPosition, true))
    }

    Box(
        modifier.fillMaxSize().background(
            Brush.verticalGradient(listOf(Color(0xFF080D16), Color(0xFF102238), Color(0xFF080D16)))
        )
    ) {
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(horizontal = 16.dp),
            contentPadding = PaddingValues(top = 18.dp, bottom = 28.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp)
        ) {
            item {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text("THE TITANS", color = Color(0xFF63BDFF), fontSize = 11.sp, fontWeight = FontWeight.ExtraBold)
                        Text("Squad & Players", color = SoftWhite, fontSize = 27.sp, fontWeight = FontWeight.Black)
                        Text("${players.size} players in the team", color = Color(0xFFB7C8D9), fontSize = 12.sp)
                    }
                    if (!readOnly) Button(onClick = { showAdd = true }, shape = RoundedCornerShape(13.dp)) { Text("+ Add") }
                }
            }
            item {
                Card(
                    colors = CardDefaults.cardColors(containerColor = Color(0xFF12304B)),
                    shape = RoundedCornerShape(22.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Row(Modifier.fillMaxWidth().padding(16.dp), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                        Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text("BTT SQUAD", color = Color(0xFF8CD2FF), fontSize = 10.sp, fontWeight = FontWeight.ExtraBold)
                            Text("One squad. One mission.", color = SoftWhite, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                            Text("Explore player profiles and positions.", color = Color(0xFFB7C8D9), fontSize = 11.sp)
                        }
                        Text("BTT", color = Color(0xFF62BCFF), fontSize = 30.sp, fontWeight = FontWeight.Black)
                    }
                }
            }
            item {
                OutlinedTextField(
                    value = search, onValueChange = { search = it },
                    modifier = Modifier.fillMaxWidth(),
                    placeholder = { Text("Search name or jersey number") },
                    singleLine = true,
                    shape = RoundedCornerShape(16.dp),
                    colors = OutlinedTextFieldDefaults.colors(
                        focusedBorderColor = Color(0xFF55B8FF),
                        unfocusedBorderColor = Color(0xFF35485E),
                        focusedTextColor = SoftWhite,
                        unfocusedTextColor = SoftWhite
                    )
                )
            }
            item {
                Row(horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                    positions.forEach { position ->
                        val active = selectedPosition == position
                        Surface(
                            onClick = { selectedPosition = position },
                            color = if (active) Color(0xFF168BFF) else Color(0xFF18283B),
                            shape = RoundedCornerShape(50)
                        ) {
                            Text(position, modifier = Modifier.padding(horizontal = 11.dp, vertical = 8.dp),
                                color = if (active) Color.White else Color(0xFFB7C8D9),
                                fontSize = 10.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }
            item { Text("PLAYER ROSTER  •  ${visible.size} SHOWN", color = Color(0xFF9FB4C9), fontSize = 10.sp, fontWeight = FontWeight.ExtraBold) }
            items(visible, key = { it.id }) { player ->
                Card(
                    onClick = { selectedPlayer = player },
                    colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)),
                    shape = RoundedCornerShape(18.dp),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Row(Modifier.fillMaxWidth().padding(13.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Surface(color = Color(0xFF123D63), shape = RoundedCornerShape(13.dp)) {
                            Text("#${player.number}", modifier = Modifier.padding(horizontal = 13.dp, vertical = 13.dp),
                                color = Color(0xFF79C8FF), fontWeight = FontWeight.Black, fontSize = 16.sp)
                        }
                        Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text(player.name, color = SoftWhite, fontSize = 15.sp, fontWeight = FontWeight.Bold)
                            Text(player.position.uppercase(), color = Color(0xFF8EA7BF), fontSize = 10.sp, fontWeight = FontWeight.Bold)
                        }
                        Text("PROFILE  ›", color = Color(0xFF62BCFF), fontSize = 10.sp, fontWeight = FontWeight.ExtraBold)
                        if (!readOnly) TextButton(onClick = { editing = player }) { Text("Edit") }
                    }
                }
            }
            if (visible.isEmpty()) {
                item { Text("No players found. Try another search.", color = Color(0xFFB7C8D9), modifier = Modifier.padding(12.dp)) }
            }
            if (readOnly) {
                item { Text("VIEW ONLY • Squad changes are managed by BTT Admin.", color = Color(0xFF8299B0), fontSize = 10.sp) }
            }
        }
    }

    selectedPlayer?.let { player ->
        AlertDialog(
            onDismissRequest = { selectedPlayer = null },
            containerColor = Color(0xFF142235),
            title = {
                Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                    Text("PLAYER PROFILE", color = Color(0xFF62BCFF), fontSize = 10.sp, fontWeight = FontWeight.ExtraBold)
                    Text(player.name, color = SoftWhite, fontSize = 24.sp, fontWeight = FontWeight.Black)
                }
            },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Surface(color = Color(0xFF123D63), shape = RoundedCornerShape(12.dp)) {
                            Text("#${player.number}", Modifier.padding(14.dp), color = Color(0xFF79C8FF), fontSize = 20.sp, fontWeight = FontWeight.Black)
                        }
                        Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Text("POSITION", color = Color(0xFF8EA7BF), fontSize = 10.sp, fontWeight = FontWeight.Bold)
                            Text(player.position, color = SoftWhite, fontWeight = FontWeight.Bold)
                        }
                    }
                    HorizontalDivider(color = Color(0xFF34485E))
                    Text("Career statistics will appear here as verified match data is recorded.", color = Color(0xFFB7C8D9), fontSize = 12.sp, lineHeight = 18.sp)
                }
            },
            confirmButton = { TextButton(onClick = { selectedPlayer = null }) { Text("CLOSE", color = Color(0xFF62BCFF)) } }
        )
    }
    if (showAdd && !readOnly) PlayerEditor(
        title = "Add Player", initial = null, onDismiss = { showAdd = false },
        onConfirm = { name, number, position ->
            val nextId = (players.maxOfOrNull { it.id } ?: 0L) + 1L
            onSave(players + Player(nextId, name, number, position))
            showAdd = false
        }
    )
    if (!readOnly) editing?.let { selected ->
        PlayerEditor(
            title = "Edit ${selected.name}", initial = selected, onDismiss = { editing = null },
            onConfirm = { name, number, position ->
                onSave(players.map { if (it.id == selected.id) selected.copy(name = name, number = number, position = position) else it })
                editing = null
            },
            onDelete = { onSave(players.filterNot { it.id == selected.id }); editing = null }
        )
    }
}

'''
s = s[:start] + replacement + s[end:]
source.write_text(s)
print("Premium squad and player profile refresh applied.")
