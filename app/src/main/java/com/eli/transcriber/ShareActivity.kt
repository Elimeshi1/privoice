package com.eli.transcriber

import android.Manifest
import android.app.Activity
import android.content.ClipData
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.widget.Toast
import java.io.File

/** Invisible share target: hands the shared files to the service and closes. */
class ShareActivity : Activity() {
    private var uris: List<Uri> = emptyList()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        uris = when (intent?.action) {
            Intent.ACTION_SEND -> listOfNotNull(intent.getParcelableExtra(Intent.EXTRA_STREAM, Uri::class.java))
            Intent.ACTION_SEND_MULTIPLE -> intent.getParcelableArrayListExtra(Intent.EXTRA_STREAM, Uri::class.java) ?: emptyList()
            else -> emptyList()
        }.ifEmpty { intent?.clipData?.let { c -> (0 until c.itemCount).mapNotNull { c.getItemAt(it).uri } } ?: emptyList() }
        if (uris.isEmpty()) { Toast.makeText(this, getString(R.string.no_audio_received), Toast.LENGTH_SHORT).show(); finish(); return }
        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 1)
        } else go()
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) = go()

    private fun intentFor(list: List<Uri>, grant: Boolean) = Intent(this, TranscribeService::class.java).apply {
        clipData = ClipData.newRawUri("audio", list[0]).also { c -> list.drop(1).forEach { c.addItem(ClipData.Item(it)) } }
        if (grant) addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    }

    private fun go() {
        Toast.makeText(this, if (uris.size > 1) getString(R.string.transcribing_n, uris.size) else getString(R.string.transcribing_one), Toast.LENGTH_SHORT).show()
        try {
            startForegroundService(intentFor(uris, grant = true))
            showIfLong(uris)
            finish()
        } catch (_: SecurityException) {
            // the sender's grant can't be passed on: copy the files while we still hold it
            Thread {
                val dir = File(cacheDir, "shared").apply { mkdirs() }
                val copies = uris.mapIndexedNotNull { i, u ->
                    runCatching {
                        val f = File(dir, "${System.currentTimeMillis()}_$i")
                        contentResolver.openInputStream(u)!!.use { inp -> f.outputStream().use { inp.copyTo(it) } }
                        Uri.fromFile(f)
                    }.getOrNull()
                }
                runOnUiThread {
                    if (copies.isNotEmpty()) { startForegroundService(intentFor(copies, grant = false)); showIfLong(copies) }
                    else Toast.makeText(this, getString(R.string.no_read_permission), Toast.LENGTH_LONG).show()
                    finish()
                }
            }.start()
        }
    }

    /**
     * Long recordings: open the app on its progress card. Android gives a visible app the whole CPU, while a
     * background one (even with a foreground service) may be held to a fraction of it: minutes instead of seconds.
     */
    private fun showIfLong(list: List<Uri>) {
        val ms = list.sumOf { u ->
            runCatching {
                val r = android.media.MediaMetadataRetriever()
                try { r.setDataSource(this, u); r.extractMetadata(android.media.MediaMetadataRetriever.METADATA_KEY_DURATION)?.toLong() ?: 0L }
                finally { r.release() }
            }.getOrDefault(0L)
        }
        if (ms > LONG_MS) startActivity(Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP))
    }

    companion object { const val LONG_MS = 3 * 60_000L }
}
