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
        const val CHUNK_S = 600L
        const val PIECE_MIN_S = 60L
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
        @Volatile private var asrSha: String? = null
        @Volatile private var lidSha: String? = null

        fun notifId(id: Long) = (id and 0x7fffffff).toInt()

        fun download(ctx: Context, file: String) =
            ctx.startForegroundService(Intent(ctx, TranscribeService::class.java).setAction(ACTION_DOWNLOAD).putExtra("file", file))
    }

    private val pending = AtomicInteger(0)
    @Volatile private var lastStartId = 0
    private lateinit var nm: NotificationManager
    @Volatile private var fgTypes = 0

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(NotificationChannel(CH_PROGRESS, getString(R.string.ch_progress), NotificationManager.IMPORTANCE_LOW))
        nm.createNotificationChannel(NotificationChannel(CH_RESULT, getString(R.string.ch_result), NotificationManager.IMPORTANCE_HIGH))
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        lastStartId = startId
        // Model downloads are a data transfer (dataSync); transcription is local media processing
        // (mediaProcessing on Android 15+, which has no such type before, so dataSync there).
        val type = if (intent?.action == ACTION_DOWNLOAD || Build.VERSION.SDK_INT < 35)
            ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC else ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROCESSING
        fgTypes = fgTypes or type
        startForeground(FG_ID, progressNotif(JobStatus(getString(R.string.waiting))), fgTypes or type)
        UpdateWorker.schedule(this)
        if (intent?.action == ACTION_DOWNLOAD) {
            val m = Catalog.model(this, intent.getStringExtra("file") ?: return START_NOT_STICKY) ?: return START_NOT_STICKY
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
        fgTypes = 0
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelfResult(lastStartId)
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
    @Synchronized private fun status(s: JobStatus, force: Boolean = true) {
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
    } catch (_: Exception) { null } ?: (uri.lastPathSegment ?: getString(R.string.untitled))

    private fun asset(name: String) = assets.open(name).use { it.readBytes() }

    private fun fetch(m: AsrModel) {
        val name = Languages.modelName(this, m)
        val item = Catalog.item(this, m.file + ".gz") ?: return
        try {
            ModelStore.download(this, m.file, item, Updates.validModel(this)) { p ->
                AppState.downloads.value = AppState.downloads.value + (m.file to p)
                status(JobStatus(getString(R.string.downloading_model, name), getString(R.string.size_mb, m.mb), p), force = false)
            }
        } finally {
            AppState.downloads.value = AppState.downloads.value - m.file
            AppState.modelsVersion.value++
        }
    }

    private fun ensureAsr(m: AsrModel) {
        if (asrFile == m.file && asr != 0L && asrSha == ModelStore.installedSha(this, m.file)) return
        status(JobStatus(getString(R.string.loading_model, Languages.modelName(this, m))))
        if (asr != 0L) { Native.free(asr); asr = 0L; asrFile = null }
        val v = vad ?: asset("silero_vad.onnx").also { vad = it }
        val p = para ?: asset("tinypar.tpar").also { para = it }
        asr = Native.load(ModelStore.bytes(this, m.file), v, p)
        check(asr != 0L) { getString(R.string.model_load_failed) }
        asrFile = m.file
        asrSha = ModelStore.installedSha(this, m.file)
    }

    private fun ensureLid() {
        val sha = ModelStore.installedSha(this, "tinylid.bin")
        if (lid != 0L && lidSha == sha) return
        if (lid != 0L) Native.lidFree(lid)
        lid = Native.lidLoad(ModelStore.bytes(this, "tinylid.bin"))
        lidSha = sha
    }

    /** Pieces of about [CHUNK_S] seconds, each cut at the quietest 300 ms near its end: memory stays flat for long files. */
    private fun plan(pcm: AudioDecoder.Pcm, chunkS: Long): List<Pair<Long, Int>> {
        val rate = AudioDecoder.RATE.toLong()
        val chunk = chunkS * rate
        val out = ArrayList<Pair<Long, Int>>()
        var start = 0L
        while (pcm.samples - start > chunk * 6 / 5) {
            val winStart = start + chunk - 20 * rate
            val win = pcm.read(winStart, (20 * rate).toInt())
            val hop = 480
            val e = DoubleArray(win.size / hop) { f -> var x = 0.0; for (i in f * hop until (f + 1) * hop) x += win[i] * win[i]; x }
            var best = 0; var bestSum = Double.MAX_VALUE
            for (f in 0..e.size - 10) { val sum = (f until f + 10).sumOf { e[it] }; if (sum < bestSum) { bestSum = sum; best = f } }
            val cut = winStart + (best + 5) * hop
            out += start to (cut - start).toInt()
            start = cut
        }
        out += start to (pcm.samples - start).toInt()
        return out
    }

    private fun process(uri: Uri) {
        val name = displayName(uri)
        val id = System.currentTimeMillis()
        val pcmFile = java.io.File(cacheDir, "pcm_$id.raw")
        try { transcribe(uri, name, id, pcmFile) } finally {
            // debug builds keep the decoded audio, to replay it off the phone
            if (BuildConfig.DEBUG) runCatching { pcmFile.copyTo(java.io.File(getExternalFilesDir(null), "last.raw"), true) }
            pcmFile.delete()
        }
    }

    private fun transcribe(uri: Uri, name: String, id: Long, pcmFile: java.io.File) {
        val t0 = SystemClock.elapsedRealtime()
        status(JobStatus(getString(R.string.decoding), name, 0f))
        val pcm = AudioDecoder.decode(this, uri, pcmFile) { p -> status(JobStatus(getString(R.string.decoding), name, p), force = false) }
        val dur = fmtDuration(pcm.seconds)
        val tDecode = SystemClock.elapsedRealtime()

        status(JobStatus(getString(R.string.detecting, dur), name))
        ensureLid()
        val head = pcm.read(0, 90 * AudioDecoder.RATE)
        val top = Languages.parse(Native.lidDetect(lid, head, LID_SECONDS))
        Log.i(TAG, "lid: $top")
        val choice = try { Languages.choose(this, top) } catch (e: Languages.Unsupported) {
            // maybe the project added it since the last check
            if (Catalog.refresh(this, maxAgeMs = 3600_000L)) Languages.choose(this, top) else throw e
        }

        if (!ModelStore.isInstalled(this, choice.model)) {
            pending.incrementAndGet()  // keep the service alive while the download runs on this thread
            try { fetch(choice.model) } finally { pending.decrementAndGet() }
        }
        ensureAsr(choice.model)
        val langs = Languages.resolve(choice.langs, Native.langs(asr).orEmpty().split(',').filter { it.isNotEmpty() })

        val label = Languages.name(this, choice.langs.firstOrNull() ?: choice.model.langs.first())
        val title = getString(R.string.transcribing, label, dur)
        status(JobStatus(title, name, 0f))
        val tAsr = SystemClock.elapsedRealtime()
        // Long files: pieces on every core at once (one thread each); short ones: one piece on the big cores.
        val cores = Runtime.getRuntime().availableProcessors().coerceIn(1, 8)
        val parallel = pcm.seconds > 2 * PIECE_MIN_S && cores > 2
        val chunks = if (parallel) plan(pcm, (pcm.seconds / (4 * cores)).toLong().coerceIn(PIECE_MIN_S, CHUNK_S)) else plan(pcm, CHUNK_S)
        val results = arrayOfNulls<List<Subtitles.W>>(chunks.size)
        val chunkLang = arrayOfNulls<String>(chunks.size)
        val done = FloatArray(chunks.size)
        val live = StringBuilder()  // the first piece's text, for the notification
        fun runChunk(i: Int) {
            val (start, n) = chunks[i]
            val job = Native.fileNewFromPcm(asr, pcm.file.path, start, n.toLong(), langs.joinToString(","), BEAM)
            check(job != 0L) { getString(R.string.model_load_failed) }
            val out = ArrayList<Subtitles.W>()
            try {
                while (true) {
                    val piece = Subtitles.parse(Native.fileNext(job) ?: break, start / AudioDecoder.RATE.toFloat())
                    out += piece
                    done[i] = Native.fileProgress(job) * n
                    var tail = ""
                    if (i == 0 || !parallel) synchronized(live) {
                        Subtitles.appendText(live, piece)
                        tail = if (live.length > 300) "…" + live.takeLast(300) else live.toString()
                    }
                    val p = (chunks.withIndex().sumOf { (k, c) -> if (results[k] != null) c.second.toDouble() else 0.0 } +
                        done.withIndex().sumOf { (k, d) -> if (results[k] == null) d.toDouble() else 0.0 }) / pcm.samples
                    status(JobStatus(title, tail.trim().ifEmpty { name }, p.toFloat()), force = false)
                }
                chunkLang[i] = Native.fileLang(job)
            } finally { Native.fileFree(job) }
            results[i] = out
        }
        if (!parallel) chunks.indices.forEach(::runChunk) else {
            Native.setThreads(asr, 1)
            val next = java.util.concurrent.atomic.AtomicInteger()
            val err = java.util.concurrent.atomic.AtomicReference<Throwable>()
            val threads = (0 until minOf(cores, chunks.size)).map { w ->
                Thread(null, {
                    Native.unpin()
                    android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_FOREGROUND)
                    while (err.get() == null) {
                        val i = next.getAndIncrement()
                        if (i >= chunks.size) break
                        try { runChunk(i) } catch (t: Throwable) { err.compareAndSet(null, t) }
                    }
                }, "asr-$w", 16L shl 20).apply { start() }
            }
            try { threads.forEach { it.join() } } finally { Native.setThreads(asr, 0) }
            err.get()?.let { throw it }
        }
        val words = results.flatMap { it.orEmpty() }
        val sb = StringBuilder().also { Subtitles.appendText(it, words) }
        val lang = chunkLang.firstOrNull { it != null } ?: langs.firstOrNull() ?: choice.model.langs.first()
        val tEnd = SystemClock.elapsedRealtime()
        Log.i(TAG, "transcribed ${pcm.seconds}s ($lang, ${chunks.size} chunks): decode ${(tDecode - t0) / 1000f}s, " +
            "recognize ${(tEnd - tAsr) / 1000f}s, total ${(tEnd - t0) / 1000f}s")

        val text = sb.toString().trim().ifEmpty { getString(R.string.no_speech) }
        Store.save(this, Entry(id, name, pcm.seconds, text, lang, Subtitles.cues(words)))
        postResult(id, "${Languages.name(this, lang)} · $dur", text)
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
        val shown = if (text.length > MAX_NOTIF_CHARS) text.take(MAX_NOTIF_CHARS) + "…\n" + getString(R.string.full_text_hint) else text
        val n = Notification.Builder(this, CH_RESULT)
            .setSmallIcon(R.drawable.ic_notif)
            .setColor(getColor(R.color.brand))
            .setContentTitle(getString(R.string.result_title, meta))
            .setContentText(text.lineSequence().first())
            .setStyle(Notification.BigTextStyle().bigText(shown))
            .setContentIntent(open)
            .setAutoCancel(true)
            .addAction(Notification.Action.Builder(icon, getString(R.string.copy), copy).build())
            .addAction(Notification.Action.Builder(icon, getString(R.string.share), share).build())
            .build()
        nm.notify(nid, n)
    }

    private fun postError(t: Throwable) {
        Log.e(TAG, "failed", t)
        val n = Notification.Builder(this, CH_RESULT)
            .setSmallIcon(R.drawable.ic_notif)
            .setColor(getColor(R.color.brand))
            .setContentTitle(getString(if (t is Languages.Unsupported) R.string.unsupported_title else R.string.failed))
            .setContentText(when (t) {
                is Languages.Unsupported -> getString(R.string.unsupported_text, Languages.name(this, t.lang))
                is ModelStore.Incompatible -> getString(R.string.needs_app_update)
                else -> t.message ?: t.javaClass.simpleName
            })
            .setAutoCancel(true)
            .build()
        nm.notify(notifId(System.currentTimeMillis()), n)
    }
}
