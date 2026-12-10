package com.eli.transcriber

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import org.json.JSONArray
import java.util.Calendar

data class Cue(val start: Float, val end: Float, val text: String)

data class Entry(val id: Long, val name: String, val seconds: Float, val text: String, val lang: String, val cues: List<Cue> = emptyList())

/** A list row: no full text, only a preview (around the match when searching). */
data class Row(val id: Long, val name: String, val seconds: Float, val lang: String, val preview: String)

/** Transcripts in SQLite: the list and search read only what they show, so thousands stay fast. */
object Store {
    private class Db(ctx: Context) : SQLiteOpenHelper(ctx, "transcripts.db", null, 1) {
        init { setWriteAheadLoggingEnabled(true) }
        override fun onCreate(db: SQLiteDatabase) {
            db.execSQL("CREATE TABLE entries(id INTEGER PRIMARY KEY, name TEXT NOT NULL, seconds REAL NOT NULL, lang TEXT NOT NULL, text TEXT NOT NULL, cues TEXT)")
        }
        override fun onUpgrade(db: SQLiteDatabase, old: Int, new: Int) {}
    }

    @Volatile private var helper: Db? = null
    private fun db(ctx: Context) = (helper ?: synchronized(this) { helper ?: Db(ctx.applicationContext).also { helper = it } }).writableDatabase

    fun save(ctx: Context, e: Entry) {
        val cues = JSONArray().apply { e.cues.forEach { put(JSONArray().put(it.start.toDouble()).put(it.end.toDouble()).put(it.text)) } }
        db(ctx).insertWithOnConflict("entries", null, ContentValues().apply {
            put("id", e.id); put("name", e.name); put("seconds", e.seconds.toDouble()); put("lang", e.lang)
            put("text", e.text); put("cues", cues.toString())
        }, SQLiteDatabase.CONFLICT_REPLACE)
        AppState.storeVersion.value++
    }

    fun get(ctx: Context, id: Long): Entry? =
        db(ctx).rawQuery("SELECT id,name,seconds,lang,text,cues FROM entries WHERE id=?", arrayOf(id.toString())).use { c ->
            if (!c.moveToFirst()) return null
            val cues = runCatching {
                val a = JSONArray(c.getString(5) ?: "[]")
                (0 until a.length()).map { a.getJSONArray(it).let { x -> Cue(x.getDouble(0).toFloat(), x.getDouble(1).toFloat(), x.getString(2)) } }
            }.getOrDefault(emptyList())
            Entry(c.getLong(0), c.getString(1), c.getFloat(2), c.getString(4), c.getString(3), cues)
        }

    /** Newest first; with [q], only those whose text or name contains it (case-insensitive for Latin letters). */
    fun list(ctx: Context, q: String = ""): List<Row> {
        val db = db(ctx)
        val c = if (q.isBlank()) db.rawQuery(
            "SELECT id,name,seconds,lang,substr(text,1,300) FROM entries ORDER BY id DESC", null)
        else {
            val like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            db.rawQuery("SELECT id,name,seconds,lang,substr(text,max(1,instr(lower(text),lower(?))-80),300),instr(lower(text),lower(?)) FROM entries " +
                "WHERE text LIKE ? ESCAPE '\\' OR name LIKE ? ESCAPE '\\' ORDER BY id DESC", arrayOf(q, q, like, like))
        }
        return c.use {
            val out = ArrayList<Row>(it.count)
            val cut = it.columnCount > 5
            while (it.moveToNext()) {
                // a preview that starts mid-text starts at a word, after an ellipsis
                val p = it.getString(4)
                val preview = if (cut && it.getInt(5) > 81) "…" + p.substringAfter(' ', p) else p
                out += Row(it.getLong(0), it.getString(1), it.getFloat(2), it.getString(3), preview)
            }
            out
        }
    }

    fun delete(ctx: Context, id: Long) {
        db(ctx).delete("entries", "id=?", arrayOf(id.toString()))
        AppState.storeVersion.value++
    }

    /** Debug builds only: [n] made-up transcripts, to measure the list and search at scale. */
    fun seed(ctx: Context, n: Int) {
        val words = ("שלום מה נשמע אני רוצה לבדוק את האפליקציה הזאת היום בבוקר נפגשנו בתל אביב ליד התחנה המרכזית " +
            "the quick brown fox jumps over the lazy dog meeting tomorrow budget project deadline client invoice").split(' ')
        val r = java.util.Random(1)
        val db = db(ctx)
        db.beginTransaction()
        try {
            val now = System.currentTimeMillis()
            for (i in 0 until n) {
                val text = (0 until 300 + r.nextInt(900)).joinToString(" ") { words[r.nextInt(words.size)] }
                db.insert("entries", null, ContentValues().apply {
                    put("id", now - i * 60_000L); put("name", "seed_$i.ogg"); put("seconds", 30.0 + r.nextInt(600))
                    put("lang", if (i % 3 == 0) "en" else "he"); put("text", text); put("cues", "[]")
                })
            }
            db.setTransactionSuccessful()
        } finally { db.endTransaction() }
        AppState.storeVersion.value++
    }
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
