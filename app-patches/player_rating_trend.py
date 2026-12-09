from pathlib import Path
import sys

p = Path(sys.argv[1]) / "app/src/main/java/com/bttscore/app/PlayerProfilesScreen.kt"
s = p.read_text(encoding="utf-8")
if "RATING TREND • LAST MATCHES" in s:
    print("Player rating trend chart already present.")
    raise SystemExit(0)

imports = [
    "import androidx.compose.foundation.Canvas",
    "import androidx.compose.ui.geometry.Offset",
]
for line in imports:
    if line not in s:
        s = s.replace("import androidx.compose.foundation.background", line + "\nimport androidx.compose.foundation.background", 1)

anchor = '''                            } else {
                                personalRatings.take(20).forEach { record ->
'''
replacement = '''                            } else {
                                val trendRatings = personalRatings.take(8).reversed()
                                Column(
                                    Modifier.fillMaxWidth().background(Color(0xFF202D3E), RoundedCornerShape(12.dp)).padding(12.dp),
                                    verticalArrangement = Arrangement.spacedBy(8.dp)
                                ) {
                                    Text("RATING TREND • LAST MATCHES", color = blue, style = MaterialTheme.typography.labelLarge)
                                    Text("Original rating only • Oldest to newest", color = Color(0xFF9FB4C9), style = MaterialTheme.typography.bodySmall)
                                    Canvas(Modifier.fillMaxWidth().height(116.dp)) {
                                        val left = 10f
                                        val right = size.width - 10f
                                        val top = 8f
                                        val bottom = size.height - 8f
                                        repeat(5) { index ->
                                            val y = top + (bottom - top) * index / 4f
                                            drawLine(Color(0xFF35465B), Offset(left, y), Offset(right, y), strokeWidth = 1.dp.toPx())
                                        }
                                        val points = trendRatings.mapIndexed { index, item ->
                                            val x = if (trendRatings.size <= 1) (left + right) / 2f
                                                else left + (right - left) * index / (trendRatings.size - 1).toFloat()
                                            val value = item.originalRating.coerceIn(0, 100) / 100f
                                            Offset(x, bottom - value * (bottom - top))
                                        }
                                        points.zipWithNext().forEach { (a, b) ->
                                            drawLine(Color(0xFF70C8FF), a, b, strokeWidth = 3.dp.toPx())
                                        }
                                        points.forEach { point ->
                                            drawCircle(Color(0xFF70C8FF), radius = 4.dp.toPx(), center = point)
                                            drawCircle(Color(0xFF151D2A), radius = 1.8.dp.toPx(), center = point)
                                        }
                                    }
                                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                                        Text("Oldest: ${formatPlayerRating(trendRatings.first().originalRating)}", color = white, style = MaterialTheme.typography.labelSmall)
                                        Text("Latest: ${formatPlayerRating(trendRatings.last().originalRating)}", color = white, style = MaterialTheme.typography.labelSmall)
                                    }
                                }
                                personalRatings.take(20).forEach { record ->
'''
if anchor not in s:
    raise SystemExit("Rating history list anchor not found")
s = s.replace(anchor, replacement, 1)
p.write_text(s, encoding="utf-8")
print("Player rating trend chart patch applied.")
