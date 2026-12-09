#!/usr/bin/env python3
"""Premium first-pass dashboard refresh for BTT SCORE."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
source = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
s = source.read_text()

imports = [
    "import androidx.compose.foundation.background",
    "import androidx.compose.ui.graphics.Brush",
    "import androidx.compose.animation.core.RepeatMode",
    "import androidx.compose.animation.core.animateFloat",
    "import androidx.compose.animation.core.infiniteRepeatable",
    "import androidx.compose.animation.core.rememberInfiniteTransition",
    "import androidx.compose.animation.core.tween",
    "import androidx.compose.ui.graphics.graphicsLayer",
]
for line in imports:
    if line not in s:
        anchor = "import androidx.compose.foundation.Image"
        s = s.replace(anchor, anchor + "\n" + line, 1)

# Wire the Home header shortcut to the real Team Hub destination.
s = s.replace(
    'HomeScreen(Modifier.padding(padding), players.size, matches.size)',
    'HomeScreen(Modifier.padding(padding), players.size, matches.size) { selectedTab = "Team Hub" }',
    1
)

start = s.index("@Composable\nprivate fun HomeScreen(")
end = s.index("// Set these URLs later", start)

replacement = r'''@Composable
private fun HomeScreen(
    modifier: Modifier = Modifier,
    playerCount: Int,
    matchCount: Int,
    onTeamHubClick: () -> Unit = {}
) {
    val pulse = rememberInfiniteTransition(label = "bttHeroPulse")
    val heroScale by pulse.animateFloat(
        initialValue = 1f,
        targetValue = 1.025f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 1800),
            repeatMode = RepeatMode.Reverse
        ),
        label = "bttHeroScale"
    )
    Box(
        modifier = modifier
            .fillMaxSize()
            .background(
                Brush.verticalGradient(
                    listOf(Color(0xFF080D16), Color(0xFF0D1C2D), Color(0xFF080D16))
                )
            )
    ) {
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(horizontal = 18.dp),
            contentPadding = PaddingValues(top = 20.dp, bottom = 28.dp),
            verticalArrangement = Arrangement.spacedBy(18.dp)
        ) {
            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Image(
                            painter = painterResource(id = R.drawable.btt_team_logo),
                            contentDescription = "BTT Team official logo",
                            modifier = Modifier.size(58.dp)
                        )
                        Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text("BTT SCORE", fontSize = 27.sp, fontWeight = FontWeight.Black, color = SoftWhite)
                            Text("BSI TECH TITANS", color = Color(0xFF55B8FF), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                    Surface(onClick = onTeamHubClick, color = Color(0xFF12304B), shape = RoundedCornerShape(50)) {
                        Text(
                            "TEAM HUB",
                            modifier = Modifier.padding(horizontal = 11.dp, vertical = 8.dp),
                            color = Color(0xFF7CCBFF),
                            fontSize = 10.sp,
                            fontWeight = FontWeight.ExtraBold
                        )
                    }
                }
            }
            item {
                Card(
                    modifier = Modifier.fillMaxWidth().graphicsLayer {
                        scaleX = heroScale
                        scaleY = heroScale
                    },
                    colors = CardDefaults.cardColors(containerColor = Color(0xFF102944)),
                    shape = RoundedCornerShape(26.dp)
                ) {
                    Column(
                        modifier = Modifier.fillMaxWidth().padding(20.dp),
                        verticalArrangement = Arrangement.spacedBy(10.dp)
                    ) {
                        Text("WELCOME TO THE ARENA", color = Color(0xFF70C8FF), fontSize = 11.sp, fontWeight = FontWeight.ExtraBold)
                        Text("One team.\nOne standard.\nBTT.", color = SoftWhite, fontSize = 29.sp, lineHeight = 34.sp, fontWeight = FontWeight.Black)
                        Text(
                            "Your team's matches, players and performance — all in one place.",
                            color = Color(0xFFB7C8D9),
                            fontSize = 13.sp,
                            lineHeight = 19.sp
                        )
                        Surface(color = Color(0xFF168BFF), shape = RoundedCornerShape(12.dp)) {
                            Text(
                                "BUILT FOR BTT TECH TITANS",
                                modifier = Modifier.padding(horizontal = 13.dp, vertical = 9.dp),
                                color = Color.White,
                                fontSize = 10.sp,
                                fontWeight = FontWeight.ExtraBold
                            )
                        }
                    }
                }
            }
            item {
                Column(verticalArrangement = Arrangement.spacedBy(11.dp)) {
                    Text("TEAM OVERVIEW", color = Color(0xFF9FB4C9), fontSize = 12.sp, fontWeight = FontWeight.ExtraBold)
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        StatTile("SQUAD", playerCount.toString(), Modifier.weight(1f))
                        StatTile("MATCHES", matchCount.toString(), Modifier.weight(1f))
                        StatTile("WINS", "—", Modifier.weight(1f))
                    }
                }
            }
            item {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(containerColor = Panel),
                    shape = RoundedCornerShape(22.dp)
                ) {
                    Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("MATCH CENTER", color = Color(0xFF55B8FF), fontSize = 11.sp, fontWeight = FontWeight.ExtraBold)
                        Text("Every match tells a story.", color = SoftWhite, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                        Text(
                            "Fixtures, live scores, match events and results will be organized here.",
                            color = Color(0xFFB8C5D3),
                            fontSize = 13.sp,
                            lineHeight = 19.sp
                        )
                    }
                }
            }
            item {
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    colors = CardDefaults.cardColors(containerColor = Panel),
                    shape = RoundedCornerShape(22.dp)
                ) {
                    Column(Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("PERFORMANCE TRACKER", color = Color(0xFF55B8FF), fontSize = 11.sp, fontWeight = FontWeight.ExtraBold)
                        Text("Progress beyond the score.", color = SoftWhite, fontSize = 19.sp, fontWeight = FontWeight.Bold)
                        Text(
                            "Player ratings, goals, assists and season analytics will build each player's career profile.",
                            color = Color(0xFFB8C5D3),
                            fontSize = 13.sp,
                            lineHeight = 19.sp
                        )
                    }
                }
            }
        }
    }
}


'''
s = s[:start] + replacement + s[end:]

# Refine the shared stat tile visual style without changing its data contract.
old = '''private fun StatTile(title: String, value: String, modifier: Modifier = Modifier) {
    Card(modifier, colors = CardDefaults.cardColors(containerColor = Panel), shape = RoundedCornerShape(14.dp)) {
        Column(Modifier.padding(12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text(value, fontSize = 22.sp, fontWeight = FontWeight.Bold, color = ElectricBlue)
            Text(title, color = Color.LightGray, fontSize = 12.sp)
        }
    }
}'''
new = '''private fun StatTile(title: String, value: String, modifier: Modifier = Modifier) {
    Card(
        modifier,
        colors = CardDefaults.cardColors(containerColor = Color(0xFF142235)),
        shape = RoundedCornerShape(18.dp)
    ) {
        Column(
            Modifier.fillMaxWidth().padding(vertical = 16.dp, horizontal = 8.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(5.dp)
        ) {
            Text(value, fontSize = 25.sp, fontWeight = FontWeight.Black, color = Color(0xFF62BCFF))
            Text(title, color = Color(0xFFB7C8D9), fontSize = 10.sp, fontWeight = FontWeight.Bold)
        }
    }
}'''
if old not in s:
    raise SystemExit("Could not locate StatTile block; refusing unsafe patch.")
s = s.replace(old, new, 1)
source.write_text(s)
print("Premium dashboard refresh applied.")
