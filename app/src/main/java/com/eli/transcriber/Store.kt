package com.eli.transcriber

import android.content.Context
import org.json.JSONObject
import java.io.File
import java.util.Calendar

data class Entry(val id: Long, val name: String, val seconds: Float, val text: String, val lang: String = "he")

/** Transcripts kept in filesDir/history/<id>.json. */
object Store {
    private fun dir(ctx: Context) = File(ctx.filesDir, "history").apply { mkdirs() }

    fun save(ctx: Context, e: Entry) {
        val o = JSONObject().put("id", e.id).put("name", e.name).put("seconds", e.seconds.toDouble())
            .put("text", e.text).put("lang", e.lang)
        File(dir(ctx), "${e.id}.json").writeText(o.toString())
        AppState.storeVersion.value++
    }

    fun get(ctx: Context, id: Long): Entry? {
        val f = File(dir(ctx), "$id.json")
        if (!f.exists()) return null
        val o = JSONObject(f.readText())
        return Entry(o.getLong("id"), o.optString("name"), o.optDouble("seconds").toFloat(), o.optString("text"),
            o.optString("lang", "he"))
    }

    fun all(ctx: Context): List<Entry> =
        (dir(ctx).listFiles() ?: emptyArray()).mapNotNull { it.nameWithoutExtension.toLongOrNull() }
            .sortedDescending().mapNotNull { get(ctx, it) }

    fun delete(ctx: Context, id: Long) { File(dir(ctx), "$id.json").delete(); AppState.storeVersion.value++ }
}

fun fmtDuration(s: Float): String {
    val t = s.toInt()
    return if (t >= 3600) "%d:%02d:%02d".format(t / 3600, t / 60 % 60, t % 60) else "%d:%02d".format(t / 60, t % 60)
}

fun fmtWhen(ctx: Context, ms: Long): String {
    val time = android.text.format.DateFormat.getTimeFormat(ctx).format(java.util.Date(ms))
    val midnight = Calendar.getInstance().apply {
        set(Calendar.HOUR_OF_DAY, 0); set(Calendar.MINUTE, 0); set(Calendar.SECOND, 0); set(Calendar.MILLISECOND, 0)
    }.timeInMillis
    return when {
        ms >= midnight -> ctx.getString(R.string.today_at, time)
        ms >= midnight - 86_400_000L -> ctx.getString(R.string.yesterday_at, time)
        else -> android.text.format.DateUtils.formatDateTime(ctx, ms,
            android.text.format.DateUtils.FORMAT_SHOW_DATE or android.text.format.DateUtils.FORMAT_ABBREV_MONTH) + " · " + time
    }
}
