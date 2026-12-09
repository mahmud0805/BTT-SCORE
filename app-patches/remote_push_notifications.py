import sys
from pathlib import Path
root = Path(sys.argv[1])
main = root / "app/src/main/java/com/bttscore/app/MainActivity.kt"
manifest = root / "app/src/main/AndroidManifest.xml"
s = main.read_text()
if "import com.google.firebase.messaging.FirebaseMessaging" not in s:
    s = s.replace("import kotlinx.coroutines.delay", "import kotlinx.coroutines.delay\nimport com.google.firebase.messaging.FirebaseMessaging")
s = s.replace("        setContent { BttScoreApp(this) }", '        FirebaseMessaging.getInstance().subscribeToTopic("btt_team")\n        setContent { BttScoreApp(this) }', 1)
main.write_text(s)
(root / "app/src/main/java/com/bttscore/app/BttFirebaseMessagingService.kt").write_text("""package com.bttscore.app

import android.app.NotificationChannel
import android.app.NotificationManager
import android.os.Build
import org.json.JSONArray
import org.json.JSONObject
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage

class BttFirebaseMessagingService : FirebaseMessagingService() {
    override fun onMessageReceived(message: RemoteMessage) {
        super.onMessageReceived(message)
        val title = message.notification?.title ?: message.data["title"] ?: "BTT SCORE"
        val body = message.notification?.body ?: message.data["body"] ?: "New team update"
        val prefs = getSharedPreferences("btt_score", MODE_PRIVATE)
        val saved = try { JSONArray(prefs.getString("notifications", "[]") ?: "[]") } catch (_: Exception) { JSONArray() }
        val updated = JSONArray()
        updated.put(JSONObject().put("id", "push-" + System.currentTimeMillis()).put("title", title).put("body", body).put("createdAt", System.currentTimeMillis()))
        for (i in 0 until minOf(saved.length(), 99)) updated.put(saved.getJSONObject(i))
        prefs.edit().putString("notifications", updated.toString()).apply()
        val channelId = "btt_team_updates"
        val manager = getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            manager.createNotificationChannel(NotificationChannel(channelId, "BTT Team Updates", NotificationManager.IMPORTANCE_DEFAULT))
        }
        val notification = NotificationCompat.Builder(this, channelId)
            .setSmallIcon(R.mipmap.ic_launcher)
            .setContentTitle(title.take(80))
            .setContentText(body.take(220))
            .setStyle(NotificationCompat.BigTextStyle().bigText(body.take(220)))
            .setAutoCancel(true)
            .setPriority(NotificationCompat.PRIORITY_DEFAULT)
            .build()
        try {
            NotificationManagerCompat.from(this).notify((System.currentTimeMillis() % Int.MAX_VALUE).toInt(), notification)
        } catch (_: SecurityException) { }
    }
}
""")
m = manifest.read_text()
if "BttFirebaseMessagingService" not in m:
    m = m.replace('        <receiver android:name=".MatchReminderReceiver" android:enabled="true" android:exported="false" />',
'''        <service android:name=".BttFirebaseMessagingService" android:exported="false">
            <intent-filter><action android:name="com.google.firebase.MESSAGING_EVENT" /></intent-filter>
        </service>
        <receiver android:name=".MatchReminderReceiver" android:enabled="true" android:exported="false" />''')
manifest.write_text(m)
gradle = root / "app/build.gradle.kts"
g = gradle.read_text()
if "com.google.firebase:firebase-messaging" not in g:
    g = g.replace('implementation("com.google.firebase:firebase-firestore")', 'implementation("com.google.firebase:firebase-firestore")\n    implementation("com.google.firebase:firebase-messaging")\n    implementation("androidx.core:core-ktx:1.15.0")')
gradle.write_text(g)
print("FCM Android client integration applied.")
