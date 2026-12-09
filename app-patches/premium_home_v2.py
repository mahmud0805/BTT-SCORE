#!/usr/bin/env python3
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/"app/src/main/java/com/bttscore/app/MainActivity.kt"
s=p.read_text(encoding="utf-8")
# Explicit imports required by the premium dashboard decorations.
for imp in ("import androidx.compose.foundation.BorderStroke", "import androidx.compose.foundation.shape.CircleShape"):
    if imp not in s:
        package_end = s.find("\\n", s.find("package "))
        if package_end < 0: raise SystemExit("Kotlin package declaration missing")
        s = s[:package_end+1] + imp + "\\n" + s[package_end+1:]

old='HomeScreen(Modifier.padding(padding), players.size, matches.size) { selectedTab = "Team Hub" }'
new='''HomeScreen(Modifier.padding(padding), players, matches, matchEvents,
                    { selectedTab = "Team Hub" }, { selectedTab = "Matches" },
                    { selectedTab = "Players" }, { selectedTab = "Progress" },
                    { selectedTab = "Football News" }, { selectedTab = "Notifications" })'''
if old not in s: raise SystemExit("HomeScreen call not found")
s=s.replace(old,new,1)
a=s.index("@Composable\nprivate fun HomeScreen(")
b=s.index("// Set these URLs later",a)
body=r'''@Composable
private fun HomeScreen(
    modifier: Modifier = Modifier,
    players: List<Player>,
    matches: List<MatchRecord>,
    events: List<MatchEvent>,
    onTeamHubClick: () -> Unit = {},
    onMatchesClick: () -> Unit = {},
    onSquadClick: () -> Unit = {},
    onProgressClick: () -> Unit = {},
    onNewsClick: () -> Unit = {},
    onNotificationsClick: () -> Unit = {}
) {
    val live = matches.firstOrNull { it.status.contains("live", true) || it.clockState == "RUNNING" }
    val next = matches.firstOrNull { it.status.contains("scheduled", true) || it.status.contains("upcoming", true) }
    val latest = matches.firstOrNull { it.status.contains("completed", true) || it.status.contains("full", true) }
    val goals = events.count { it.eventType.equals("Goal", true) || it.eventType.equals("Penalty Goal", true) }
    val assists = events.count { it.eventType.equals("Assist", true) }
    val scorer = events.filter { it.eventType.equals("Goal", true) || it.eventType.equals("Penalty Goal", true) }.groupingBy { it.playerName }.eachCount().maxByOrNull { it.value }
    val homeScore = live?.let { m -> events.count { it.matchId == m.id && (it.eventType.equals("Goal", true) || it.eventType.equals("Penalty Goal", true)) } } ?: 0
    val awayScore = live?.let { m -> events.count { it.matchId == m.id && it.eventType.equals("Opponent Goal", true) } } ?: 0
    val lastHome = latest?.let { m -> events.count { it.matchId == m.id && (it.eventType.equals("Goal", true) || it.eventType.equals("Penalty Goal", true)) } } ?: 0
    val lastAway = latest?.let { m -> events.count { it.matchId == m.id && it.eventType.equals("Opponent Goal", true) } } ?: 0
    Box(modifier.fillMaxSize().background(Brush.verticalGradient(listOf(Color(0xFF050B14),Color(0xFF0A1B2D),Color(0xFF07101D))))) {
        LazyColumn(Modifier.fillMaxSize().padding(horizontal=16.dp),contentPadding=PaddingValues(top=16.dp,bottom=28.dp),verticalArrangement=Arrangement.spacedBy(16.dp)) {
            item {
                Row(Modifier.fillMaxWidth(),verticalAlignment=Alignment.CenterVertically,horizontalArrangement=Arrangement.SpaceBetween) {
                    Row(verticalAlignment=Alignment.CenterVertically,horizontalArrangement=Arrangement.spacedBy(10.dp)) {
                        Image(painterResource(id=R.drawable.btt_team_logo),contentDescription="BTT official logo",modifier=Modifier.size(52.dp))
                        Column { Text("BTT SCORE",color=SoftWhite,fontSize=24.sp,fontWeight=FontWeight.Black); Text("BSI TECH TITANS  •  MATCHDAY HUB",color=Color(0xFF70C8FF),fontSize=9.sp,fontWeight=FontWeight.ExtraBold) }
                    }
                    Surface(onClick=onNotificationsClick,color=Color(0xFF142B43),shape=CircleShape,border=BorderStroke(1.dp,Color(0xFF28547A))) { Box(Modifier.size(42.dp),contentAlignment=Alignment.Center) { Text("♢",color=Color(0xFF8BD2FF),fontSize=23.sp) } }
                }
            }
            item {
                Card(Modifier.fillMaxWidth(),shape=RoundedCornerShape(25.dp),colors=CardDefaults.cardColors(containerColor=Color.Transparent)) {
                    Column(Modifier.fillMaxWidth().background(Brush.linearGradient(listOf(Color(0xFF164A78),Color(0xFF0C2340),Color(0xFF101A30)))).padding(20.dp),verticalArrangement=Arrangement.spacedBy(10.dp)) {
                        Text("⚡  THE TITANS ARE READY",color=Color(0xFF9DDBFF),fontSize=10.sp,fontWeight=FontWeight.ExtraBold)
                        Text("PLAY BOLD.\nTRACK EVERY MOMENT.",color=Color.White,fontSize=27.sp,lineHeight=31.sp,fontWeight=FontWeight.Black)
                        Text("Your club. Your players. Every match, in one place.",color=Color(0xFFC1D4E7),fontSize=12.sp)
                        Row(horizontalArrangement=Arrangement.spacedBy(8.dp)) {
                            Button(onClick=onMatchesClick,shape=RoundedCornerShape(12.dp),colors=ButtonDefaults.buttonColors(containerColor=Color(0xFF078CFF))) { Text("MATCH CENTER  →",fontSize=10.sp,fontWeight=FontWeight.ExtraBold) }
                            OutlinedButton(onClick=onTeamHubClick,shape=RoundedCornerShape(12.dp),border=BorderStroke(1.dp,Color(0xFF5CAFEA))) { Text("TEAM HUB",color=Color.White,fontSize=10.sp) }
                        }
                    }
                }
            }
            item {
                Text("CLUB OVERVIEW",color=Color(0xFFB7C9DC),fontSize=11.sp,fontWeight=FontWeight.ExtraBold,letterSpacing=1.sp)
                Row(horizontalArrangement=Arrangement.spacedBy(8.dp)) {
                    PremiumHomeStat("SQUAD",players.size.toString(),"PLAYERS",Modifier.weight(1f))
                    PremiumHomeStat("MATCHES",matches.size.toString(),"FIXTURES",Modifier.weight(1f))
                    PremiumHomeStat("GOALS",goals.toString(),"SCORED",Modifier.weight(1f))
                }
            }
            item {
                Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceBetween,verticalAlignment=Alignment.CenterVertically) {
                    Text("MATCHDAY",color=Color(0xFFB7C9DC),fontSize=11.sp,fontWeight=FontWeight.ExtraBold,letterSpacing=1.sp)
                    TextButton(onClick=onMatchesClick) { Text("VIEW ALL  →",color=Color(0xFF67C5FF),fontSize=10.sp) }
                }
                if(live!=null) {
                    Card(colors=CardDefaults.cardColors(containerColor=Color(0xFF172C42)),shape=RoundedCornerShape(22.dp),modifier=Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(16.dp),verticalArrangement=Arrangement.spacedBy(10.dp)) {
                            Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceBetween) { Text("● LIVE MATCH",color=Color(0xFFFF7882),fontSize=10.sp,fontWeight=FontWeight.Black); Text(live.period+"  •  "+(live.elapsedSeconds/60).toString()+"'",color=Color(0xFFB7C9DC),fontSize=10.sp) }
                            Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceAround,verticalAlignment=Alignment.CenterVertically) {
                                Text("BTT TITANS",color=Color.White,fontWeight=FontWeight.Bold,fontSize=12.sp)
                                Text(homeScore.toString()+"  :  "+awayScore.toString(),color=Color.White,fontSize=30.sp,fontWeight=FontWeight.Black)
                                Text(live.opponent,color=Color.White,fontWeight=FontWeight.Bold,fontSize=12.sp)
                            }
                            Button(onClick=onMatchesClick,modifier=Modifier.fillMaxWidth(),shape=RoundedCornerShape(12.dp)) { Text("OPEN LIVE CENTER") }
                        }
                    }
                } else if(next!=null) {
                    Card(colors=CardDefaults.cardColors(containerColor=Color(0xFF142B43)),shape=RoundedCornerShape(22.dp),modifier=Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(17.dp),verticalArrangement=Arrangement.spacedBy(11.dp)) {
                            Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceBetween) { Text("NEXT FIXTURE",color=Color(0xFF72C9FF),fontSize=10.sp,fontWeight=FontWeight.ExtraBold); Text("UPCOMING",color=Color(0xFF75E0B0),fontSize=9.sp,fontWeight=FontWeight.Black) }
                            Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceAround,verticalAlignment=Alignment.CenterVertically) {
                                Column(horizontalAlignment=Alignment.CenterHorizontally) { Image(painterResource(id=R.drawable.btt_team_logo),contentDescription="BTT",modifier=Modifier.size(46.dp)); Text("BTT TITANS",color=Color.White,fontSize=10.sp,fontWeight=FontWeight.Bold) }
                                Text("VS",color=Color(0xFFFFD34F),fontSize=24.sp,fontWeight=FontWeight.Black)
                                Column(horizontalAlignment=Alignment.CenterHorizontally) { Text("⚽",fontSize=30.sp); Text(next.opponent,color=Color.White,fontSize=11.sp,fontWeight=FontWeight.Bold) }
                            }
                            HorizontalDivider(color=Color(0xFF31516C))
                            Text("▣  "+next.date+"   •   "+next.venue,color=Color(0xFFB7C9DC),fontSize=11.sp)
                            Button(onClick=onMatchesClick,modifier=Modifier.fillMaxWidth(),shape=RoundedCornerShape(12.dp)) { Text("VIEW MATCH DETAILS  →") }
                        }
                    }
                } else {
                    Card(colors=CardDefaults.cardColors(containerColor=Color(0xFF142B43)),shape=RoundedCornerShape(20.dp),modifier=Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(17.dp)) { Text("NO UPCOMING FIXTURE",color=Color.White,fontWeight=FontWeight.Bold); Text("Your next match will appear here when scheduled.",color=Color(0xFFB7C9DC),fontSize=12.sp); TextButton(onClick=onMatchesClick) { Text("OPEN MATCHES →",color=Color(0xFF67C5FF)) } }
                    }
                }
            }
            item {
                Text("QUICK ACCESS",color=Color(0xFFB7C9DC),fontSize=11.sp,fontWeight=FontWeight.ExtraBold,letterSpacing=1.sp)
                Row(horizontalArrangement=Arrangement.spacedBy(8.dp)) {
                    PremiumQuickAction("♙","SQUAD",Modifier.weight(1f),onSquadClick)
                    PremiumQuickAction("▤","STATS",Modifier.weight(1f),onProgressClick)
                    PremiumQuickAction("♧","NEWS",Modifier.weight(1f),onNewsClick)
                    PremiumQuickAction("♜","TEAM",Modifier.weight(1f),onTeamHubClick)
                }
            }
            item {
                Card(colors=CardDefaults.cardColors(containerColor=Color(0xFF111F30)),shape=RoundedCornerShape(20.dp),modifier=Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(16.dp),verticalArrangement=Arrangement.spacedBy(9.dp)) {
                        Text("PLAYER SPOTLIGHT",color=Color(0xFF70C8FF),fontSize=10.sp,fontWeight=FontWeight.ExtraBold)
                        if(scorer!=null) {
                            Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceBetween,verticalAlignment=Alignment.CenterVertically) {
                                Column { Text(scorer.key,color=Color.White,fontSize=19.sp,fontWeight=FontWeight.Black); Text("CURRENT TOP SCORER",color=Color(0xFF9DB4C9),fontSize=9.sp,fontWeight=FontWeight.Bold) }
                                Text(scorer.value.toString()+" ⚽",color=Color(0xFFFFD34F),fontSize=23.sp,fontWeight=FontWeight.Black)
                            }
                        } else Text("Top performers appear as match events are recorded.",color=Color(0xFFB7C9DC),fontSize=12.sp)
                        HorizontalDivider(color=Color(0xFF2A4057))
                        Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceBetween) { Text("Assists recorded",color=Color(0xFF9DB4C9),fontSize=11.sp); Text(assists.toString(),color=Color.White,fontWeight=FontWeight.Bold) }
                        Row(Modifier.fillMaxWidth(),horizontalArrangement=Arrangement.SpaceBetween) { Text("Completed matches",color=Color(0xFF9DB4C9),fontSize=11.sp); Text(matches.count { it.status.contains("completed",true) || it.status.contains("full",true) }.toString(),color=Color.White,fontWeight=FontWeight.Bold) }
                    }
                }
            }
            if(latest!=null) item {
                Text("LAST RESULT",color=Color(0xFFB7C9DC),fontSize=11.sp,fontWeight=FontWeight.ExtraBold)
                Card(colors=CardDefaults.cardColors(containerColor=Color(0xFF142235)),shape=RoundedCornerShape(18.dp),modifier=Modifier.fillMaxWidth()) {
                    Row(Modifier.fillMaxWidth().padding(15.dp),verticalAlignment=Alignment.CenterVertically,horizontalArrangement=Arrangement.SpaceBetween) {
                        Column { Text("BTT  vs  "+latest.opponent,color=Color.White,fontWeight=FontWeight.Bold); Text(latest.date,color=Color(0xFF9DB4C9),fontSize=10.sp) }
                        Text(lastHome.toString()+" - "+lastAway.toString(),color=Color(0xFF79C9FF),fontSize=22.sp,fontWeight=FontWeight.Black)
                    }
                }
            }
            item { Text("BTT SCORE  •  BUILT FOR THE TITANS",color=Color(0xFF6CBFFF),fontSize=9.sp,fontWeight=FontWeight.ExtraBold) }
        }
    }
}

@Composable
private fun PremiumHomeStat(title:String,value:String,foot:String,modifier:Modifier=Modifier) {
    Card(modifier,colors=CardDefaults.cardColors(containerColor=Color(0xFF14263A)),shape=RoundedCornerShape(17.dp)) {
        Column(Modifier.fillMaxWidth().padding(vertical=14.dp,horizontal=4.dp),horizontalAlignment=Alignment.CenterHorizontally,verticalArrangement=Arrangement.spacedBy(4.dp)) {
            Text(value,color=Color(0xFF73C8FF),fontSize=23.sp,fontWeight=FontWeight.Black)
            Text(title,color=Color.White,fontSize=9.sp,fontWeight=FontWeight.ExtraBold)
            Text(foot,color=Color(0xFF8199B1),fontSize=8.sp,fontWeight=FontWeight.Bold)
        }
    }
}

@Composable
private fun PremiumQuickAction(icon:String,label:String,modifier:Modifier=Modifier,onClick:()->Unit) {
    Card(onClick=onClick,modifier=modifier,colors=CardDefaults.cardColors(containerColor=Color(0xFF14263A)),shape=RoundedCornerShape(16.dp)) {
        Column(Modifier.fillMaxWidth().padding(vertical=13.dp),horizontalAlignment=Alignment.CenterHorizontally,verticalArrangement=Arrangement.spacedBy(6.dp)) {
            Text(icon,color=Color(0xFF73C8FF),fontSize=23.sp,fontWeight=FontWeight.Bold)
            Text(label,color=Color(0xFFDCE8F4),fontSize=9.sp,fontWeight=FontWeight.ExtraBold)
        }
    }
}

'''
s=s[:a]+body+s[b:]
p.write_text(s,encoding="utf-8")
print("Premium home v2 applied")
