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
                    if (copies.isNotEmpty()) startForegroundService(intentFor(copies, grant = false))
                    else Toast.makeText(this, getString(R.string.no_read_permission), Toast.LENGTH_LONG).show()
                    finish()
                }
            }.start()
        }
    }
}
