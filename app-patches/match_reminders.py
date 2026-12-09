import sys
from pathlib import Path
root=Path(sys.argv[1])
src=root/'app/src/main/java/com/bttscore/app'
manifest=root/'app/src/main/AndroidManifest.xml'
main=src/'MainActivity.kt'
text=main.read_text()
if 'MatchReminderScheduler.sync' not in text:
    text=text.replace('import android.content.Intent\n','import android.content.Intent\nimport android.app.AlarmManager\nimport android.app.PendingIntent\nimport android.app.NotificationChannel\nimport android.app.NotificationManager\nimport android.os.Build\nimport java.time.LocalDate\nimport java.time.LocalDateTime\nimport java.time.LocalTime\nimport java.time.ZoneId\nimport java.time.format.DateTimeFormatter\nimport java.util.Locale\n')
    text=text.replace('        setContent { BttScoreApp(this) }','''        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) != android.content.pm.PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(android.Manifest.permission.POST_NOTIFICATIONS), 4102)
        }
        setContent { BttScoreApp(this) }''')
    text=text.replace('    val firebase = remember { FirebaseRepository() }','''    LaunchedEffect(matches) {
        MatchReminderScheduler.sync(context, matches)
    }
    val firebase = remember { FirebaseRepository() }''')
    main.write_text(text)
manifest_text=manifest.read_text()
if 'MatchReminderReceiver' not in manifest_text:
    manifest_text=manifest_text.replace('<uses-permission android:name="android.permission.INTERNET" />','''<uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />''')
    manifest_text=manifest_text.replace('    </application>','''        <receiver android:name=".MatchReminderReceiver" android:enabled="true" android:exported="false" />
    </application>''')
    manifest.write_text(manifest_text)
receiver=src/'MatchReminderReceiver.kt'
receiver.write_text(r'''package com.bttscore.app

import android.app.AlarmManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Build
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.LocalTime
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale

object MatchReminderScheduler {
    private const val CHANNEL_ID = "btt_match_reminders"
    private fun parseDate(raw: String): LocalDate? {
        val patterns = listOf("dd MMM yyyy", "d MMM yyyy", "dd MMMM yyyy", "d MMMM yyyy", "yyyy-MM-dd", "dd/MM/yyyy", "d/M/yyyy")
        for (pattern in patterns) try {
            return LocalDate.parse(raw.trim(), DateTimeFormatter.ofPattern(pattern, Locale.ENGLISH))
        } catch (_: Exception) {}
        return null
    }
    fun sync(context: Context, matches: List<MatchRecord>) {
        val manager = context.getSystemService(Context.ALARM_SERVICE) as AlarmManager
        val prefs = context.getSharedPreferences("btt_match_reminders", Context.MODE_PRIVATE)
        val oldIds = prefs.getStringSet("scheduled_ids", emptySet()) ?: emptySet()
        oldIds.forEach { id -> cancel(context, manager, id.toLongOrNull() ?: return@forEach) }
        val newIds = mutableSetOf<String>()
        val now = System.currentTimeMillis()
        matches.filter { it.status.equals("Scheduled", true) }.forEach { match ->
            val date = parseDate(match.date) ?: return@forEach
            val reminder = date.minusDays(1).atTime(LocalTime.of(9, 0))
                .atZone(ZoneId.systemDefault()).toInstant().toEpochMilli()
            if (reminder <= now) return@forEach
            val intent = Intent(context, MatchReminderReceiver::class.java).apply {
                putExtra("match_id", match.id)
                putExtra("opponent", match.opponent)
                putExtra("date", match.date)
                putExtra("venue", match.venue)
            }
            val pending = PendingIntent.getBroadcast(context, match.id.toInt(), intent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
            manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, reminder, pending)
            newIds.add(match.id.toString())
        }
        prefs.edit().putStringSet("scheduled_ids", newIds).apply()
    }
    private fun cancel(context: Context, manager: AlarmManager, id: Long) {
        val intent = Intent(context, MatchReminderReceiver::class.java)
        val pending = PendingIntent.getBroadcast(context, id.toInt(), intent,
            PendingIntent.FLAG_NO_CREATE or PendingIntent.FLAG_IMMUTABLE)
        if (pending != null) manager.cancel(pending)
    }
    fun show(context: Context, id: Long, opponent: String, date: String, venue: String) {
        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        if (Build.VERSION.SDK_INT >= 26) nm.createNotificationChannel(
            NotificationChannel(CHANNEL_ID, "Match reminders", NotificationManager.IMPORTANCE_DEFAULT)
        )
        val open = PendingIntent.getActivity(context, id.toInt(),
            context.packageManager.getLaunchIntentForPackage(context.packageName),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        val notification = if (Build.VERSION.SDK_INT >= 26) {
            android.app.Notification.Builder(context, CHANNEL_ID)
        } else {
            @Suppress("DEPRECATION") android.app.Notification.Builder(context)
        }.setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle("Match tomorrow • BTT vs $opponent")
            .setContentText("$date • $venue")
            .setStyle(android.app.Notification.BigTextStyle().bigText("Your BTT match is tomorrow. $date • $venue"))
            .setContentIntent(open).setAutoCancel(true).build()
        if (Build.VERSION.SDK_INT < 33 || context.checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS) == android.content.pm.PackageManager.PERMISSION_GRANTED) {
            nm.notify(id.toInt(), notification)
        }
    }
}

class MatchReminderReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        MatchReminderScheduler.show(context, intent.getLongExtra("match_id", 0L),
            intent.getStringExtra("opponent") ?: "Opponent",
            intent.getStringExtra("date") ?: "",
            intent.getStringExtra("venue") ?: "")
    }
}
''')
print("Added local scheduled match reminders and notification permission.")
