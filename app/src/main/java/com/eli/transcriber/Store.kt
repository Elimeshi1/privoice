package com.eli.transcriber

import android.content.Context
import org.json.JSONObject
import java.io.File

data class Entry(val id: Long, val name: String, val seconds: Float, val text: String)

/** Transcripts kept in filesDir/history/<id>.json. */
object Store {
    private fun dir(ctx: Context) = File(ctx.filesDir, "history").apply { mkdirs() }

    fun save(ctx: Context, e: Entry) {
        val o = JSONObject().put("id", e.id).put("name", e.name).put("seconds", e.seconds.toDouble()).put("text", e.text)
        File(dir(ctx), "${e.id}.json").writeText(o.toString())
    }

    fun get(ctx: Context, id: Long): Entry? {
        val f = File(dir(ctx), "$id.json")
        if (!f.exists()) return null
        val o = JSONObject(f.readText())
        return Entry(o.getLong("id"), o.optString("name"), o.optDouble("seconds").toFloat(), o.optString("text"))
    }

    fun all(ctx: Context): List<Entry> =
        (dir(ctx).listFiles() ?: emptyArray()).mapNotNull { it.nameWithoutExtension.toLongOrNull() }
            .sortedDescending().mapNotNull { get(ctx, it) }

    fun delete(ctx: Context, id: Long) { File(dir(ctx), "$id.json").delete() }
}

fun fmtDuration(s: Float): String {
    val t = s.toInt()
    return if (t >= 3600) "%d:%02d:%02d".format(t / 3600, t / 60 % 60, t % 60) else "%d:%02d".format(t / 60, t % 60)
}
