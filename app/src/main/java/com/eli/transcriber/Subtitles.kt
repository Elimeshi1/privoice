package com.eli.transcriber

import org.json.JSONArray
import java.util.Locale

/** Words with times (from the recognizer) -> plain text, and subtitle cues for SRT / WebVTT. */
object Subtitles {
    data class W(val t: String, val s: Float, val e: Float, val j: Boolean) { val br get() = t.startsWith("\n") }

    private const val LINE = 42          // characters per subtitle line
    private const val MAX_DUR = 6f       // seconds on screen at most
    private const val GAP = 0.8f         // a pause this long starts a new cue

    fun parse(json: String, offset: Float): List<W> {
        val a = JSONArray(json)
        return (0 until a.length()).map { a.getJSONObject(it) }.map {
            W(it.getString("t"), it.getDouble("s").toFloat() + offset, it.getDouble("e").toFloat() + offset, it.optInt("j") == 1)
        }
    }

    /** Appends words as running text: "\n" words are line / paragraph breaks, joined words take no space. */
    fun appendText(sb: StringBuilder, words: List<W>) {
        for (w in words) {
            if (w.br) { while (sb.endsWith(" ")) sb.setLength(sb.length - 1); sb.append(w.t); continue }
            if (sb.isNotEmpty() && !w.j && !sb.endsWith("\n") && !sb.endsWith(" ")) sb.append(' ')
            sb.append(w.t)
        }
    }

    private fun joinWords(ws: List<W>) = buildString { for (w in ws) { if (isNotEmpty() && !w.j) append(' '); append(w.t) } }

    /** Up to two lines, split near the middle at a space (anywhere for scripts written without spaces). */
    private fun lines(t: String): String {
        if (t.length <= LINE) return t
        val mid = t.length / 2
        val sp = (0..mid).firstNotNullOfOrNull { d -> listOf(mid - d, mid + d).firstOrNull { it in 1 until t.length && t[it] == ' ' } }
        return if (sp != null) t.substring(0, sp) + "\n" + t.substring(sp + 1) else t.substring(0, mid) + "\n" + t.substring(mid)
    }

    fun cues(words: List<W>): List<Cue> {
        val out = ArrayList<Cue>()
        var cur = ArrayList<W>()
        fun flush() {
            if (cur.isEmpty()) return
            out += Cue(cur.first().s, cur.last().e, lines(joinWords(cur)))
            cur = ArrayList()
        }
        for (w in words) {
            if (w.br) { flush(); continue }
            if (cur.isNotEmpty()) {
                val len = joinWords(cur).length + 1 + w.t.length
                val last = cur.last()
                val sentenceEnd = last.t.lastOrNull() in setOf('.', '?', '!', '。', '？', '！', '؟') && joinWords(cur).length >= 20
                if (len > 2 * LINE || w.e - cur.first().s > MAX_DUR || w.s - last.e > GAP || sentenceEnd) flush()
            }
            cur += w
        }
        flush()
        // at least 0.7 s on screen, never overlapping the next cue
        return out.mapIndexed { i, c ->
            val next = out.getOrNull(i + 1)?.start ?: Float.MAX_VALUE
            c.copy(end = maxOf(c.end, minOf(c.start + 0.7f, next)))
        }
    }

    private fun ts(t: Float, sep: Char): String {
        val ms = (t * 1000).toLong().coerceAtLeast(0)
        return String.format(Locale.ROOT, "%02d:%02d:%02d%c%03d", ms / 3_600_000, ms / 60_000 % 60, ms / 1000 % 60, sep, ms % 1000)
    }

    fun srt(cues: List<Cue>) = cues.mapIndexed { i, c -> "${i + 1}\n${ts(c.start, ',')} --> ${ts(c.end, ',')}\n${c.text}\n" }.joinToString("\n")

    fun vtt(cues: List<Cue>) = "WEBVTT\n\n" + cues.joinToString("\n") { c -> "${ts(c.start, '.')} --> ${ts(c.end, '.')}\n${c.text}\n" }

    /** "1:23" / "1:02:03" for the timestamp view. */
    fun clock(t: Float) = fmtDuration(t)
}
