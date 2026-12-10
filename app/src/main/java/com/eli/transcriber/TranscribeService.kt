package com.eli.transcriber

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.drawable.Icon
import android.net.Uri
import android.os.Build
import android.os.IBinder
import android.os.SystemClock
import android.provider.OpenableColumns
import android.util.Log
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicInteger

class TranscribeService : Service() {
    companion object {
        const val CH_PROGRESS = "progress"
        const val CH_RESULT = "result"
        const val FG_ID = 1
        const val BEAM = 4
        const val LID_SECONDS = 12f
        const val MAX_NOTIF_CHARS = 5000
        const val ACTION_DOWNLOAD = "download"
        const val TAG = "Transcriber"

        // one worker thread for recognition: the models are loaded on it and it is pinned to the big cores
        private val worker = Executors.newSingleThreadExecutor { Thread(it, "asr").apply { priority = Thread.MAX_PRIORITY } }
        private val downloader = Executors.newSingleThreadExecutor { Thread(it, "download") }
        @Volatile private var vad: ByteArray? = null
        @Volatile private var para: ByteArray? = null
        @Volatile private var lid = 0L
        @Volatile private var asr = 0L
        @Volatile private var asrFile: String? = null

        fun notifId(id: Long) = (id and 0x7fffffff).toInt()

        fun download(ctx: Context, file: String) =
            ctx.startForegroundService(Intent(ctx, TranscribeService::class.java).setAction(ACTION_DOWNLOAD).putExtra("file", file))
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
        startFg(progressNotif(JobStatus("ממתין…")))
        if (intent?.action == ACTION_DOWNLOAD) {
            val m = Languages.model(intent.getStringExtra("file") ?: return START_NOT_STICKY)
            run(downloader) { fetch(m) }
            return START_NOT_STICKY
        }
        val uris = mutableListOf<Uri>()
        intent?.clipData?.let { c -> for (i in 0 until c.itemCount) c.getItemAt(i).uri?.let(uris::add) }
        if (uris.isEmpty() && pending.get() == 0) { finishIfIdle(); return START_NOT_STICKY }
        for (uri in uris) run(worker, cleanup = { if (uri.scheme == "file") uri.path?.let { java.io.File(it).delete() } }) {
            try { process(uri) } catch (t: Throwable) { postError(t) }
        }
        return START_NOT_STICKY
    }

    private fun run(ex: java.util.concurrent.ExecutorService, cleanup: () -> Unit = {}, task: () -> Unit) {
        pending.incrementAndGet()
        ex.execute {
            try { task() } catch (t: Throwable) { Log.e(TAG, "task failed", t) }
            finally {
                cleanup()
                if (pending.decrementAndGet() == 0) { AppState.job.value = null; finishIfIdle() }
            }
        }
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

    private fun progressNotif(s: JobStatus): Notification =
        Notification.Builder(this, CH_PROGRESS)
            .setSmallIcon(R.drawable.ic_notif)
            .setContentTitle(s.title)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setContentIntent(PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE))
            .setProgress(1000, (s.progress.coerceIn(0f, 1f) * 1000).toInt(), s.progress < 0)
            .apply { if (!s.detail.isNullOrBlank()) { setContentText(s.detail); style = Notification.BigTextStyle().bigText(s.detail) } }
            .build()

    private var lastUpdate = 0L
    private fun status(s: JobStatus, force: Boolean = true) {
        val now = SystemClock.elapsedRealtime()
        if (!force && now - lastUpdate < 500) return
        lastUpdate = now
        AppState.job.value = s
        nm.notify(FG_ID, progressNotif(s))
    }

    private fun displayName(uri: Uri): String = try {
        contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use {
            if (it.moveToFirst()) it.getString(0) else null
        }
    } catch (_: Exception) { null } ?: (uri.lastPathSegment ?: "הקלטה")

    private fun asset(name: String) = assets.open(name).use { it.readBytes() }

    private fun fetch(m: AsrModel) {
        val name = Languages.modelName(m)
        try {
            ModelFiles.download(this, m) { p ->
                AppState.downloads.value = AppState.downloads.value + (m.file to p)
                status(JobStatus("מוריד מודל · $name", "%.0f מ״ב".format(m.mb), p), force = false)
            }
        } finally { AppState.downloads.value = AppState.downloads.value - m.file }
    }

    private fun ensureAsr(m: AsrModel) {
        if (asrFile == m.file && asr != 0L) return
        status(JobStatus("טוען מודל · ${Languages.modelName(m)}"))
        if (asr != 0L) { Native.free(asr); asr = 0L; asrFile = null }
        val v = vad ?: asset("silero_vad.onnx").also { vad = it }
        val p = para ?: asset("tinypar.tpar").also { para = it }
        asr = Native.load(ModelFiles.bytes(this, m), v, p)
        check(asr != 0L) { "טעינת המודל נכשלה" }
        asrFile = m.file
    }

    private fun process(uri: Uri) {
        val name = displayName(uri)
        val id = System.currentTimeMillis()

        status(JobStatus("מפענח שמע", name, 0f))
        val audio = AudioDecoder.decode(this, uri) { p -> status(JobStatus("מפענח שמע", name, p), force = false) }
        val dur = fmtDuration(audio.seconds)

        status(JobStatus("מזהה שפה · $dur", name))
        if (lid == 0L) lid = Native.lidLoad(asset("tinylid.bin"))
        val top = Languages.parse(Native.lidDetect(lid, audio.pcm, LID_SECONDS))
        Log.i(TAG, "lid: $top")
        val choice = Languages.choose(top)

        if (!ModelFiles.isReady(this, choice.model)) {
            pending.incrementAndGet()  // keep the service alive while the download runs on this thread
            try { fetch(choice.model) } finally { pending.decrementAndGet() }
        }
        ensureAsr(choice.model)

        val label = Languages.name(choice.langs.firstOrNull() ?: "he")
        status(JobStatus("מתמלל · $label · $dur", name))
        val t0 = SystemClock.elapsedRealtime()
        val job = Native.fileNew(asr, audio.pcm, choice.langs.joinToString(","), BEAM)
        val sb = StringBuilder()
        var lang = choice.langs.firstOrNull() ?: "he"
        try {
            while (true) {
                val piece = Native.fileNext(job) ?: break
                if (piece.isEmpty()) continue
                if (sb.isNotEmpty() && !piece.startsWith("\n") && !sb.endsWith("\n")) sb.append(' ')
                sb.append(piece)
                val tail = if (sb.length > 300) "…" + sb.takeLast(300) else sb.toString()
                status(JobStatus("מתמלל · $label · $dur", tail.trim(), Native.fileProgress(job)), force = false)
            }
            Native.fileLang(job)?.let { lang = it }
        } finally { Native.fileFree(job) }
        Log.i(TAG, "transcribed ${audio.seconds}s in ${(SystemClock.elapsedRealtime() - t0) / 1000f}s ($lang)")

        val text = sb.toString().trim().ifEmpty { "(לא זוהה דיבור)" }
        Store.save(this, Entry(id, name, audio.seconds, text, lang))
        postResult(id, "${Languages.name(lang)} · $dur", text)
    }

    private fun postResult(id: Long, meta: String, text: String) {
        val nid = notifId(id)
        val flags = PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        fun openIntent(share: Boolean) = Intent(this, MainActivity::class.java).putExtra("id", id).putExtra("share", share)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
        val open = PendingIntent.getActivity(this, nid, openIntent(false), flags)
        val share = PendingIntent.getActivity(this, nid + 1, openIntent(true), flags)
        val copy = PendingIntent.getBroadcast(this, nid, Intent(this, CopyReceiver::class.java).putExtra("id", id), flags)
        val icon = Icon.createWithResource(this, R.drawable.ic_notif)
        val shown = if (text.length > MAX_NOTIF_CHARS) text.take(MAX_NOTIF_CHARS) + "…\n(הטקסט המלא — לחצו לפתיחה)" else text
        val n = Notification.Builder(this, CH_RESULT)
            .setSmallIcon(R.drawable.ic_notif)
            .setColor(getColor(R.color.brand))
            .setContentTitle("תמלול · $meta")
            .setContentText(text.lineSequence().first())
            .setStyle(Notification.BigTextStyle().bigText(shown))
            .setContentIntent(open)
            .setAutoCancel(true)
            .addAction(Notification.Action.Builder(icon, "העתק", copy).build())
            .addAction(Notification.Action.Builder(icon, "שתף", share).build())
            .build()
        nm.notify(nid, n)
    }

    private fun postError(t: Throwable) {
        Log.e(TAG, "failed", t)
        val n = Notification.Builder(this, CH_RESULT)
            .setSmallIcon(R.drawable.ic_notif)
            .setColor(getColor(R.color.brand))
            .setContentTitle(if (t is Languages.Unsupported) "שפה לא נתמכת" else "התמלול נכשל")
            .setContentText(t.message ?: t.javaClass.simpleName)
            .setAutoCancel(true)
            .build()
        nm.notify(notifId(System.currentTimeMillis()), n)
    }
}
