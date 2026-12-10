package com.eli.transcriber

import android.content.Context
import java.io.File
import java.io.FilterInputStream
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import java.util.zip.GZIPInputStream

data class AsrModel(val file: String, val langs: List<String>, val mb: Float, val bundled: Boolean = false)

object Languages {
    val MODELS = listOf(
        AsrModel("he.tzf", listOf("he"), 36.1f, bundled = true),
        AsrModel("en-ru-uk.tzf", listOf("en", "ru", "uk"), 33.4f),
        AsrModel("ar.tzf", listOf("ar"), 31.3f),
        AsrModel("en-es-it-pt.tzf", listOf("en", "es", "it", "pt"), 32.2f),
        AsrModel("fr-de.tzf", listOf("fr", "de"), 32.3f),
        AsrModel("en-fa.tzf", listOf("en", "fa"), 30.1f),
        AsrModel("tr-az.tzf", listOf("tr", "az"), 31.3f),
        AsrModel("pl-cs-sk.tzf", listOf("pl", "cs", "sk"), 31.8f),
        AsrModel("bg-sr-hr-bs-sl-mk.tzf", listOf("bg", "sr", "hr", "bs", "sl", "mk"), 35.8f),
        AsrModel("nl-sv-no-da-is-af.tzf", listOf("nl", "sv", "no", "da", "is", "af"), 36.5f),
        AsrModel("zh.tzf", listOf("zh"), 37.2f),
        AsrModel("ja.tzf", listOf("ja"), 37.0f),
        AsrModel("ko.tzf", listOf("ko"), 36.0f),
        AsrModel("vi.tzf", listOf("vi"), 35.1f),
        AsrModel("hi-mr-ur.tzf", listOf("hi", "mr", "ur"), 31.8f),
        AsrModel("id-ms.tzf", listOf("id", "ms"), 31.3f),
        AsrModel("kk-ky.tzf", listOf("kk", "ky"), 36.0f),
        AsrModel("uz.tzf", listOf("uz"), 34.2f),
        AsrModel("en-km.tzf", listOf("en", "km"), 30.1f),
    )

    /** tinylid code -> the model it is recognized with (en: the en-ru-uk model, as in the tinyasr demo). */
    private val MODEL_OF: Map<String, String> = buildMap {
        for (m in MODELS.asReversed()) for (l in m.langs) put(l, m.file)
    }

    /** tinylid code -> the model's own code where they differ. */
    private val CODE = mapOf("uz" to "uz-Latn", "zh" to "zh-Hans", "no" to "no-Bokmål")

    fun model(file: String) = MODELS.first { it.file == file }

    fun name(code: String): String {
        val base = code.substringBefore('-').substringBefore('_')
        val n = Locale.forLanguageTag(base).getDisplayLanguage(Locale.forLanguageTag("he"))
        return if (n.isBlank() || n == base) code else n
    }

    fun modelName(m: AsrModel) = m.langs.filter { !(it == "en" && m.langs.size > 1) }.joinToString(", ") { name(it) }
        .let { if (m.langs.size > 1 && "en" in m.langs) "$it + אנגלית" else it }

    class Choice(val model: AsrModel, val langs: List<String>, val sure: Boolean)
    class Unsupported(val lang: String) : Exception("השפה ${name(lang)} עדיין לא נתמכת")

    fun parse(s: String?): List<Pair<String, Float>> =
        s.orEmpty().split(',').mapNotNull { t -> t.split(':').takeIf { it.size == 2 }?.let { it[0] to it[1].toFloat() } }

    /** As the tinyasr demo: sure (>= 60%) -> that language; else the supported ones >= 10% in the model holding most of them. */
    fun choose(top: List<Pair<String, Float>>): Choice {
        val (l0, p0) = top.firstOrNull() ?: ("he" to 0f)
        if (p0 >= 0.6f && l0 != "other") {
            val f = MODEL_OF[l0] ?: throw Unsupported(l0)
            return Choice(model(f), listOf(CODE[l0] ?: l0), true)
        }
        val sup = top.filter { it.first in MODEL_OF && it.second >= 0.1f }
        if (sup.isEmpty()) {
            if (l0 != "other" && p0 >= 0.4f) throw Unsupported(l0)
            return Choice(model("he.tzf"), listOf("he"), false)
        }
        val mass = sup.groupBy { MODEL_OF[it.first]!! }.mapValues { e -> e.value.sumOf { it.second.toDouble() } }
        val f = mass.maxBy { it.value }.key
        return Choice(model(f), sup.filter { MODEL_OF[it.first] == f }.map { CODE[it.first] ?: it.first }, false)
    }
}

object ModelFiles {
    private fun dir(ctx: Context) = File(ctx.filesDir, "models").apply { mkdirs() }

    fun isReady(ctx: Context, m: AsrModel) = m.bundled || File(dir(ctx), m.file).exists()

    fun bytes(ctx: Context, m: AsrModel): ByteArray =
        if (m.bundled) ctx.assets.open(m.file).use { it.readBytes() } else File(dir(ctx), m.file).readBytes()

    fun delete(ctx: Context, m: AsrModel) { if (!m.bundled) File(dir(ctx), m.file).delete() }

    private class Counting(inp: InputStream, val onBytes: (Long) -> Unit) : FilterInputStream(inp) {
        var n = 0L
        override fun read(b: ByteArray, off: Int, len: Int): Int = super.read(b, off, len).also { if (it > 0) { n += it; onBytes(n) } }
    }

    /** Downloads (gzip) and unpacks the model; onProgress 0..1. */
    @Synchronized
    fun download(ctx: Context, m: AsrModel, onProgress: (Float) -> Unit) {
        if (isReady(ctx, m)) return
        val conn = URL("${BASE_URL}${m.file}.gz").openConnection() as HttpURLConnection
        conn.connectTimeout = 15_000; conn.readTimeout = 30_000
        try {
            check(conn.responseCode == 200) { "הורדת המודל נכשלה (${conn.responseCode})" }
            val total = conn.contentLengthLong.takeIf { it > 0 } ?: (m.mb * 1_000_000).toLong()
            val part = File(dir(ctx), m.file + ".part")
            GZIPInputStream(Counting(conn.inputStream) { onProgress((it.toFloat() / total).coerceIn(0f, 1f)) }, 1 shl 16).use { inp ->
                part.outputStream().use { inp.copyTo(it, 1 shl 16) }
            }
            check(part.renameTo(File(dir(ctx), m.file)))
        } finally { conn.disconnect() }
    }

    /** Pinned to the tinyasr commit the native library was built from (model files are versioned with it). */
    private const val BASE_URL = "https://raw.githubusercontent.com/dkaraush/tinyasr/529f4b15dcef77c7f05787aa0f056b9a29fc5dc5/models/"
}
