package com.eli.transcriber

import android.app.Activity
import android.app.NotificationManager
import android.os.Bundle
import android.text.format.DateFormat
import android.view.ViewGroup
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView

/** One transcript, full and selectable. */
class ResultActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val id = intent.getLongExtra("id", 0)
        val e = Store.get(this, id) ?: run { finish(); return }

        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        root.addView(TextView(this).apply {
            text = "${DateFormat.format("dd/MM/yyyy HH:mm", e.id)} · ${fmtDuration(e.seconds)}\n${e.name}"
            textSize = 13f; alpha = 0.6f; setPadding(0, 0, 0, dp(8))
        })
        val body = TextView(this).apply { text = e.text; textSize = 19f; setTextIsSelectable(true); setLineSpacing(0f, 1.25f) }
        root.addView(ScrollView(this).apply { addView(body) },
            LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        val bar = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; setPadding(0, dp(8), 0, 0) }
        fun btn(label: String, f: () -> Unit) = bar.addView(Button(this).apply { text = label; setOnClickListener { f() } },
            LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f))
        btn("העתק") { copyText(this, e.text) }
        btn("שתף") { shareText(this, e.text) }
        btn("מחק") {
            Store.delete(this, id)
            getSystemService(NotificationManager::class.java).cancel(TranscribeService.notifId(id))
            finish()
        }
        root.addView(bar)
        setContentView(root)
        fitBars(root, dp(16))

        if (intent.getBooleanExtra("share", false) && savedInstanceState == null) shareText(this, e.text)
    }
}
