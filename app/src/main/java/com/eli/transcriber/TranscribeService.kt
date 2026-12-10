package com.eli.transcriber

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.drawable.Icon
import android.net.Uri
import android.os.Build
import android.os.IBinder
import android.os.SystemClock
import android.provider.OpenableColumns
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicInteger

class TranscribeService : Service() {
    companion object {
        const val CH_PROGRESS = "progress"
        const val CH_RESULT = "result"
        const val FG_ID = 1
        const val LANGS = "he"
        const val BEAM = 4
        const val MAX_NOTIF_CHARS = 5000

        // one worker thread for the process: the models are loaded on it and it is pinned to the big cores
        private val worker = Executors.newSingleThreadExecutor { Thread(it, "asr").apply { priority = Thread.MAX_PRIORITY } }
        @Volatile private var models = 0L

        fun notifId(id: Long) = (id and 0x7fffffff).toInt()
    }

    private val pending = AtomicInteger(0)
    @Volatile private var lastStartId = 0
    private lateinit var nm: NotificationManager

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(NotificationChannel(CH_PROGRESS, "התקדמות תמלול", NotificationManager.IMPORTANCE_LOW))
        nm.createNotificationChannel(NotificationChannel(CH_RESULT, "תמלולים מוכנים", NotificationManager.IMPORTANCE_HIGH))
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        lastStartId = startId
        val uris = mutableListOf<Uri>()
        intent?.clipData?.let { c -> for (i in 0 until c.itemCount) c.getItemAt(i).uri?.let(uris::add) }
        startFg(progress("ממתין…", null, -1f))
        if (uris.isEmpty() && pending.get() == 0) { finishIfIdle(); return START_NOT_STICKY }
        for (uri in uris) {
            pending.incrementAndGet()
            worker.execute {
                try { process(uri) } catch (t: Throwable) { postError(uri, t) }
                finally {
                    if (uri.scheme == "file") uri.path?.let { java.io.File(it).delete() }
                    if (pending.decrementAndGet() == 0) finishIfIdle()
                }
            }
        }
        return START_NOT_STICKY
    }

    override fun onTimeout(startId: Int, fgsType: Int) { stopSelf() }

    private fun finishIfIdle() {
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelfResult(lastStartId)
    }

    private fun startFg(n: Notification) {
        val type = if (Build.VERSION.SDK_INT >= 35) ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROCESSING
                   else ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC
        startForeground(FG_ID, n, type)
    }

    private fun progress(title: String, body: String?, p: Float): Notification =
        Notification.Builder(this, CH_PROGRESS)
            .setSmallIcon(R.drawable.ic_mic)
            .setContentTitle(title)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setProgress(1000, (p.coerceIn(0f, 1f) * 1000).toInt(), p < 0)
            .apply { if (!body.isNullOrBlank()) { setContentText(body); style = Notification.BigTextStyle().bigText(body) } }
            .build()

    private fun update(title: String, body: String? = null, p: Float = -1f) = nm.notify(FG_ID, progress(title, body, p))

    private fun displayName(uri: Uri): String = try {
        contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use {
            if (it.moveToFirst()) it.getString(0) else null
        }
    } catch (_: Exception) { null } ?: (uri.lastPathSegment ?: "הקלטה")

    // the build unpacks models/*.gz into the APK (aapt strips .gz), so assets are plain files
    private fun asset(name: String) = assets.open(name).use { it.readBytes() }

    private fun ensureModels() {
        if (models != 0L) return
        update("טוען מודל…")
        models = Native.load(asset("he.tzf"), asset("silero_vad.onnx"), asset("tinypar.tpar"))
        check(models != 0L) { "טעינת המודל נכשלה" }
    }

    private fun process(uri: Uri) {
        val name = displayName(uri)
        val id = System.currentTimeMillis()
        ensureModels()

        var last = 0L
        fun throttled(block: () -> Unit) {
            val now = SystemClock.elapsedRealtime()
            if (now - last > 700) { last = now; block() }
        }

        update("מפענח שמע · $name", null, 0f)
        val audio = AudioDecoder.decode(this, uri) { p -> throttled { update("מפענח שמע · $name", null, p) } }
        val dur = fmtDuration(audio.seconds)
        update("מתמלל · $dur", name, -1f)

        val t0 = SystemClock.elapsedRealtime()
        val job = Native.fileNew(models, audio.pcm, LANGS, BEAM)
        val sb = StringBuilder()
        try {
            while (true) {
                val piece = Native.fileNext(job) ?: break
                if (piece.isEmpty()) continue
                if (sb.isNotEmpty() && !piece.startsWith("\n") && !sb.endsWith("\n")) sb.append(' ')
                sb.append(piece)
                throttled {
                    val tail = if (sb.length > 400) "…" + sb.takeLast(400) else sb.toString()
                    update("מתמלל · $dur", tail.trim(), Native.fileProgress(job))
                }
            }
        } finally { Native.fileFree(job) }
        val secs = (SystemClock.elapsedRealtime() - t0) / 1000f
        android.util.Log.i("Transcriber", "transcribed ${audio.seconds}s in ${secs}s")

        val text = sb.toString().trim().ifEmpty { "(לא זוהה דיבור)" }
        Store.save(this, Entry(id, name, audio.seconds, text))
        postResult(id, dur, text)
    }

    private fun postResult(id: Long, dur: String, text: String) {
        val nid = notifId(id)
        val flags = PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        val open = PendingIntent.getActivity(this, nid,
            Intent(this, ResultActivity::class.java).putExtra("id", id).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), flags)
        val share = PendingIntent.getActivity(this, nid + 1,
            Intent(this, ResultActivity::class.java).putExtra("id", id).putExtra("share", true)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), flags)
        val copy = PendingIntent.getBroadcast(this, nid,
            Intent(this, CopyReceiver::class.java).putExtra("id", id), flags)
        val icon = Icon.createWithResource(this, R.drawable.ic_mic)
        val shown = if (text.length > MAX_NOTIF_CHARS) text.take(MAX_NOTIF_CHARS) + "…\n(הטקסט המלא — לחצו לפתיחה)" else text
        val n = Notification.Builder(this, CH_RESULT)
            .setSmallIcon(R.drawable.ic_mic)
            .setContentTitle("תמלול · $dur")
            .setContentText(text.lineSequence().first())
            .setStyle(Notification.BigTextStyle().bigText(shown))
            .setContentIntent(open)
            .addAction(Notification.Action.Builder(icon, "העתק", copy).build())
            .addAction(Notification.Action.Builder(icon, "שתף", share).build())
            .addAction(Notification.Action.Builder(icon, "פתח", open).build())
            .build()
        nm.notify(nid, n)
    }

    private fun postError(uri: Uri, t: Throwable) {
        android.util.Log.e("Transcriber", "failed: $uri", t)
        val n = Notification.Builder(this, CH_RESULT)
            .setSmallIcon(R.drawable.ic_mic)
            .setContentTitle("התמלול נכשל")
            .setContentText(t.message ?: t.javaClass.simpleName)
            .build()
        nm.notify(notifId(System.currentTimeMillis()), n)
    }
}
