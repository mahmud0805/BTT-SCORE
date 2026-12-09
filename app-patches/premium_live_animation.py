#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1])
target = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
source = target.read_text(encoding="utf-8")

old = 'Text("● LIVE MATCH",color=Color(0xFFFF7882),fontSize=10.sp,fontWeight=FontWeight.Black)'
new = """val livePulse = rememberInfiniteTransition(label = "livePulse").animateFloat(
                                initialValue = 0.48f,
                                targetValue = 1f,
                                animationSpec = infiniteRepeatable(
                                    animation = tween(durationMillis = 850),
                                    repeatMode = RepeatMode.Reverse
                                ),
                                label = "livePulseAlpha"
                            ).value
                            Text("● LIVE MATCH", modifier = Modifier.graphicsLayer { alpha = livePulse },
                                color = Color(0xFFFF7882), fontSize = 10.sp, fontWeight = FontWeight.Black)"""

if old not in source:
    if 'label = "livePulseAlpha"' in source:
        print("Live match pulse animation already applied.")
        raise SystemExit(0)
    raise SystemExit("Live match label anchor not found; refusing unsafe patch.")

source = source.replace(old, new, 1)
target.write_text(source, encoding="utf-8")
print("Premium live-match pulse animation applied.")
