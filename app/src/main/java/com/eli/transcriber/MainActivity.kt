package com.eli.transcriber

import android.app.Activity
import android.content.Intent
import android.graphics.Typeface
import android.os.Bundle
import android.text.format.DateFormat
import android.view.View
import android.view.ViewGroup
import android.widget.BaseAdapter
import android.widget.LinearLayout
import android.widget.ListView
import android.widget.TextView

/** History of transcripts. */
class MainActivity : Activity() {
    private lateinit var list: ListView
    private lateinit var empty: TextView
    private var items: List<Entry> = emptyList()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        root.addView(TextView(this).apply {
            text = "תמלולים"; textSize = 26f; setTypeface(typeface, Typeface.BOLD)
        })
        root.addView(TextView(this).apply {
            text = "שתפו הקלטה או הודעה קולית (וואטסאפ, טלגרם, רשמקול) ל\"תמלל\" — הטקסט יגיע בהתראה. הכול רץ על הטלפון, בלי אינטרנט."
            textSize = 14f; alpha = 0.7f; setPadding(0, dp(4), 0, dp(12))
        })
        empty = TextView(this).apply { text = "עדיין אין תמלולים"; textSize = 16f; alpha = 0.5f; setPadding(0, dp(24), 0, 0) }
        root.addView(empty)
        list = ListView(this).apply { divider = null }
        root.addView(list, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        list.setOnItemClickListener { _, _, pos, _ ->
            startActivity(Intent(this, ResultActivity::class.java).putExtra("id", items[pos].id))
        }
        setContentView(root)
        fitBars(root, dp(16))
    }

    override fun onResume() {
        super.onResume()
        items = Store.all(this)
        empty.visibility = if (items.isEmpty()) View.VISIBLE else View.GONE
        list.adapter = object : BaseAdapter() {
            override fun getCount() = items.size
            override fun getItem(p: Int) = items[p]
            override fun getItemId(p: Int) = items[p].id
            override fun getView(p: Int, convert: View?, parent: ViewGroup): View {
                val e = items[p]
                val v = (convert as? LinearLayout) ?: LinearLayout(this@MainActivity).apply {
                    orientation = LinearLayout.VERTICAL; setPadding(0, dp(10), 0, dp(10))
                    addView(TextView(context).apply { textSize = 12f; alpha = 0.6f })
                    addView(TextView(context).apply { textSize = 16f; maxLines = 2; ellipsize = android.text.TextUtils.TruncateAt.END })
                }
                val date = DateFormat.format("dd/MM HH:mm", e.id)
                (v.getChildAt(0) as TextView).text = "$date · ${fmtDuration(e.seconds)} · ${e.name}"
                (v.getChildAt(1) as TextView).text = e.text.replace('\n', ' ')
                return v
            }
        }
    }
}
