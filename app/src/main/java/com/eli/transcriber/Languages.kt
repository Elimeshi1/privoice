package com.eli.transcriber

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FilterInputStream
import java.io.InputStream
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import java.util.zip.GZIPInputStream

/** A recognizer model listed in the tinyasr repository; its languages come from the file name ("en-ru-uk.tzf"). */
data class AsrModel(val file: String, val langs: List<String>, val size: Long, val sha: String, val url: String) {
    val mb get() = Math.round(size / 1_000_000f)
}

/** What the tinyasr repository offers: models/ as GitHub lists it, refreshed in the background; a copy ships in assets. */
object Catalog {
    private const val API = "https://api.github.com/repos/dkaraush/tinyasr/contents/models?ref=main"
    private const val MAX_AGE_MS = 6 * 3600_000L

    data class Item(val name: String, val size: Long, val sha: String, val url: String)

    @Volatile private var items: List<Item>? = null

    private fun cache(ctx: Context) = File(ctx.filesDir, "catalog.json")

    private fun parse(s: String): List<Item> {
        val a = JSONArray(s)
        return (0 until a.length()).map { a.getJSONObject(it) }.mapNotNull { o ->
            val name = o.optString("name"); val url = o.optString("url", o.optString("download_url"))
            if (name.isEmpty() || url.isEmpty()) null else Item(name, o.optLong("size"), o.optString("sha"), url)
        }
    }

    fun items(ctx: Context): List<Item> = items ?: synchronized(this) {
        items ?: runCatching { parse(cache(ctx).readText()) }.getOrNull().orEmpty()
            .ifEmpty { parse(ctx.assets.open("catalog.json").bufferedReader().readText()) }
            .also { items = it }
    }

    fun item(ctx: Context, name: String) = items(ctx).firstOrNull { it.name == name }

    fun models(ctx: Context): List<AsrModel> = items(ctx).filter { it.name.endsWith(".tzf.gz") }.map {
        val file = it.name.removeSuffix(".gz")
        AsrModel(file, file.removeSuffix(".tzf").split('-'), it.size, it.sha, it.url)
    }

    fun model(ctx: Context, file: String) = models(ctx).firstOrNull { it.file == file }

    fun ageMs(ctx: Context) = System.currentTimeMillis() - cache(ctx).lastModified()

    /** Fetches the list from GitHub when it is older than [maxAgeMs]; true when it changed. Never throws. */
    fun refresh(ctx: Context, maxAgeMs: Long = MAX_AGE_MS): Boolean = runCatching {
        if (cache(ctx).exists() && ageMs(ctx) < maxAgeMs) return false
        val c = URL(API).openConnection() as HttpURLConnection
        c.setRequestProperty("Accept", "application/vnd.github+json")
        c.setRequestProperty("User-Agent", "transcribe-android")
        c.connectTimeout = 10_000; c.readTimeout = 15_000
        try {
            if (c.responseCode != 200) return false
            val got = JSONArray(c.inputStream.bufferedReader().readText())
            val out = JSONArray()
            for (i in 0 until got.length()) got.getJSONObject(i).let { o ->
                out.put(JSONObject().put("name", o.optString("name")).put("size", o.optLong("size"))
                    .put("sha", o.optString("sha")).put("url", o.optString("download_url")))
            }
            val fresh = parse(out.toString())
            if (fresh.none { it.name.endsWith(".tzf.gz") }) return false
            val changed = fresh != items(ctx)
            cache(ctx).writeText(out.toString())
            items = fresh
            if (changed) AppState.catalogVersion.value++
            changed
        } finally { c.disconnect() }
    }.getOrDefault(false)
}

/** Downloaded files (filesDir/models), which version of each, and which ones this app version cannot read. */
object ModelStore {
    class Incompatible : Exception()

    /** tinyasr commit 529f4b15: the versions of the files shipped in assets. */
    private val ASSET_SHA = mapOf("tinylid.bin" to "bd9fb15e1a00b41bc23e5e8994e2f63b3ab2c83a")

    private fun dir(ctx: Context) = File(ctx.filesDir, "models").apply { mkdirs() }
    private fun meta(ctx: Context, name: String) = File(ctx.filesDir, name)

    private fun readMap(f: File): MutableMap<String, String> = runCatching {
        val o = JSONObject(f.readText()); o.keys().asSequence().associateWith { o.getString(it) }.toMutableMap()
    }.getOrElse { mutableMapOf() }

    private fun writeMap(f: File, m: Map<String, String>) = f.writeText(JSONObject(m).toString())

    fun file(ctx: Context, name: String) = File(dir(ctx), name)
    fun isInstalled(ctx: Context, m: AsrModel) = file(ctx, m.file).exists()

    fun installedSha(ctx: Context, name: String): String? =
        readMap(meta(ctx, "installed.json"))[name] ?: ASSET_SHA[name].takeIf { !file(ctx, name).exists() }

    fun hasUpdate(ctx: Context, m: AsrModel) = isInstalled(ctx, m) && m.sha.isNotEmpty() && installedSha(ctx, m.file) != m.sha

    /** This version of the file failed to load in this app version (a newer file format). */
    fun isIncompatible(ctx: Context, name: String, sha: String) = readMap(meta(ctx, "incompatible.json"))[name] == sha

    fun bytes(ctx: Context, name: String): ByteArray =
        file(ctx, name).takeIf { it.exists() }?.readBytes() ?: ctx.assets.open(name).use { it.readBytes() }

    fun delete(ctx: Context, m: AsrModel) {
        file(ctx, m.file).delete()
        synchronized(this) { writeMap(meta(ctx, "installed.json"), readMap(meta(ctx, "installed.json")) - m.file) }
    }

    private class Counting(inp: InputStream, val onBytes: (Long) -> Unit) : FilterInputStream(inp) {
        var n = 0L
        override fun read(b: ByteArray, off: Int, len: Int): Int = super.read(b, off, len).also { if (it > 0) { n += it; onBytes(n) } }
    }

    /**
     * Downloads [item] (gzip) unpacked as [name], keeps it only if [valid] can load it, and records its version.
     * Throws [Incompatible] when this app version cannot read it.
     */
    @Synchronized
    fun download(ctx: Context, name: String, item: Catalog.Item, valid: (ByteArray) -> Boolean, onProgress: (Float) -> Unit) {
        if (file(ctx, name).exists() && installedSha(ctx, name) == item.sha) return
        val conn = URL(item.url).openConnection() as HttpURLConnection
        conn.setRequestProperty("User-Agent", "transcribe-android")
        conn.connectTimeout = 15_000; conn.readTimeout = 30_000
        val part = File(dir(ctx), "$name.part")
        try {
            check(conn.responseCode == 200) { ctx.getString(R.string.download_failed, conn.responseCode) }
            val total = conn.contentLengthLong.takeIf { it > 0 } ?: item.size
            GZIPInputStream(Counting(conn.inputStream) { onProgress((it.toFloat() / total).coerceIn(0f, 1f)) }, 1 shl 16).use { inp ->
                part.outputStream().use { inp.copyTo(it, 1 shl 16) }
            }
            if (!valid(part.readBytes())) {
                writeMap(meta(ctx, "incompatible.json"), readMap(meta(ctx, "incompatible.json")) + (name to item.sha))
                throw Incompatible()
            }
            check(part.renameTo(file(ctx, name)))
            writeMap(meta(ctx, "installed.json"), readMap(meta(ctx, "installed.json")) + (name to item.sha))
        } finally { part.delete(); conn.disconnect() }
    }
}

object Languages {
    /** Where a language is in several models, the one the tinyasr demo uses. */
    private val PREFERRED = mapOf("en" to "en-ru-uk.tzf")

    fun locale(ctx: Context): Locale = ctx.resources.configuration.locales[0]

    fun name(ctx: Context, code: String): String {
        val base = code.substringBefore('-').substringBefore('_')
        val loc = locale(ctx)
        val n = Locale.forLanguageTag(base).getDisplayLanguage(loc)
        return if (n.isBlank() || n == base) code else n.replaceFirstChar { it.titlecase(loc) }
    }

    fun modelName(ctx: Context, m: AsrModel) = m.langs.joinToString(", ") { name(ctx, it) }

    /** The model a language is recognized with: one already on the phone, else the preferred, else the most specific. */
    fun modelFor(ctx: Context, lang: String): AsrModel? {
        val c = Catalog.models(ctx).filter { lang in it.langs && !ModelStore.isIncompatible(ctx, it.file, it.sha) }
        return c.firstOrNull { ModelStore.isInstalled(ctx, it) }
            ?: c.firstOrNull { it.file == PREFERRED[lang] }
            ?: c.minByOrNull { it.langs.size }
    }

    class Choice(val model: AsrModel, val langs: List<String>)
    class Unsupported(val lang: String) : Exception(lang)

    fun parse(s: String?): List<Pair<String, Float>> =
        s.orEmpty().split(',').mapNotNull { t -> t.split(':').takeIf { it.size == 2 }?.let { it[0] to it[1].toFloat() } }

    /** As the tinyasr demo: sure (>= 60%) -> that language; else the supported ones >= 10% in the model holding most of them. */
    fun choose(ctx: Context, top: List<Pair<String, Float>>): Choice {
        val (l0, p0) = top.firstOrNull() ?: ("other" to 0f)
        if (p0 >= 0.6f && l0 != "other") {
            val m = modelFor(ctx, l0) ?: throw Unsupported(l0)
            return Choice(m, listOf(l0))
        }
        val sup = top.filter { it.second >= 0.1f }.mapNotNull { (l, p) -> modelFor(ctx, l)?.let { Triple(l, p, it) } }
        if (sup.isEmpty()) {
            if (l0 != "other" && p0 >= 0.4f) throw Unsupported(l0)
            // nothing to go on: the phone's language, else any model already downloaded
            val dev = locale(ctx).language.let { if (it == "iw") "he" else if (it == "in") "id" else it }
            val m = modelFor(ctx, dev) ?: Catalog.models(ctx).firstOrNull { ModelStore.isInstalled(ctx, it) } ?: throw Unsupported(l0)
            return Choice(m, if (dev in m.langs) listOf(dev) else emptyList())
        }
        val best = sup.groupBy { it.third.file }.maxBy { e -> e.value.sumOf { it.second.toDouble() } }
        return Choice(best.value.first().third, best.value.map { it.first })
    }

    /** tinylid's codes in the model's own ("uz" -> "uz-Latn"): the exact code, else its first variant. */
    fun resolve(codes: List<String>, modelLangs: List<String>): List<String> = codes.map { c ->
        modelLangs.firstOrNull { it.equals(c, true) }
            ?: modelLangs.firstOrNull { it.startsWith("$c-", true) || it.startsWith("${c}_", true) } ?: c
    }.distinct()
}
