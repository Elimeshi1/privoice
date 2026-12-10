package com.eli.transcriber

import android.content.Context
import android.media.AudioFormat
import android.media.MediaCodec
import android.media.MediaExtractor
import android.media.MediaFormat
import android.net.Uri
import java.io.File
import java.io.RandomAccessFile
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.min

/**
 * Any audio or video file the platform can decode -> mono 16 kHz 16-bit PCM in a file, streamed: memory stays small
 * however long the recording is.
 */
object AudioDecoder {
    const val RATE = 16000

    /** Decoded audio: [samples] at 16 kHz, little-endian int16 in [file]. */
    class Pcm(val file: File, val samples: Long) {
        val seconds get() = samples / RATE.toFloat()

        /** [n] samples from [from] as floats (clipped to the end). */
        fun read(from: Long, n: Int): FloatArray {
            val count = min(n.toLong(), samples - from).coerceAtLeast(0).toInt()
            val bytes = ByteArray(count * 2)
            RandomAccessFile(file, "r").use { it.seek(from * 2); it.readFully(bytes) }
            val sb = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN).asShortBuffer()
            return FloatArray(count) { sb.get(it) / 32768f }
        }
    }

    private const val SPLIT_US = 5 * 60_000_000L   // longer files decode in parallel pieces
    private const val PIECES = 4
    private const val WARMUP_US = 500_000L        // decode a little before a piece, so the decoder has settled

    private fun open(ctx: Context, uri: Uri): Pair<MediaExtractor, Int> {
        val ex = MediaExtractor()
        ex.setDataSource(ctx, uri, null)
        for (i in 0 until ex.trackCount) {
            if (ex.getTrackFormat(i).getString(MediaFormat.KEY_MIME)?.startsWith("audio/") == true) { ex.selectTrack(i); return ex to i }
        }
        ex.release()
        throw IllegalArgumentException(ctx.getString(R.string.no_audio_track))
    }

    fun decode(ctx: Context, uri: Uri, out: File, onProgress: (Float) -> Unit): Pcm {
        val durUs = open(ctx, uri).let { (ex, t) ->
            val f = ex.getTrackFormat(t); ex.release()
            if (f.containsKey(MediaFormat.KEY_DURATION)) f.getLong(MediaFormat.KEY_DURATION) else 0L
        }
        if (durUs < SPLIT_US) return Pcm(out, decodeRange(ctx, uri, 0, Long.MAX_VALUE, durUs, out, onProgress))
        // Pieces side by side on several cores, then joined end to end.
        val step = durUs / PIECES
        val parts = (0 until PIECES).map { File(out.path + ".part$it") }
        val progress = FloatArray(PIECES)
        val counts = LongArray(PIECES)
        val err = java.util.concurrent.atomic.AtomicReference<Throwable>()
        try {
            (0 until PIECES).map { k ->
                Thread {
                    try {
                        val from = k * step
                        val to = if (k == PIECES - 1) Long.MAX_VALUE else (k + 1) * step
                        counts[k] = decodeRange(ctx, uri, from, to, durUs, parts[k]) { p ->
                            progress[k] = p; if (k == 0) onProgress(progress.average().toFloat())
                        }
                    } catch (t: Throwable) { err.compareAndSet(null, t) }
                }.apply { start() }
            }.forEach { it.join() }
            err.get()?.let { throw it }
            java.io.FileOutputStream(out).channel.use { dst ->
                for (f in parts) java.io.FileInputStream(f).channel.use { src -> src.transferTo(0, src.size(), dst) }
            }
        } finally { parts.forEach { it.delete() } }
        return Pcm(out, counts.sum())
    }

    /** Decodes [fromUs, toUs) to [out]; the number of 16 kHz samples written. */
    private fun decodeRange(ctx: Context, uri: Uri, fromUs: Long, toUs: Long, durUs: Long, out: File, onProgress: (Float) -> Unit): Long {
        val (ex, track) = open(ctx, uri)
        val fmt = ex.getTrackFormat(track)
        val mime = fmt.getString(MediaFormat.KEY_MIME)!!
        if (fromUs > 0) ex.seekTo((fromUs - WARMUP_US).coerceAtLeast(0), MediaExtractor.SEEK_TO_PREVIOUS_SYNC)
        val span = (minOf(toUs, durUs) - fromUs).coerceAtLeast(1)
        var channels = fmt.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
        var rate = fmt.getInteger(MediaFormat.KEY_SAMPLE_RATE)
        var floatPcm = false
        var sink = 0L  // native: downmix + resample to 16 kHz + write

        val codec = MediaCodec.createDecoderByType(mime)
        codec.configure(fmt, null, null, 0)
        codec.start()
        val info = MediaCodec.BufferInfo()
        var inputDone = false
        var outputDone = false
        try {
            while (!outputDone) {
                if (!inputDone) {
                    val ii = codec.dequeueInputBuffer(0)
                    if (ii >= 0) {
                        val n = ex.readSampleData(codec.getInputBuffer(ii)!!, 0)
                        if (n < 0 || ex.sampleTime >= toUs) {
                            codec.queueInputBuffer(ii, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM)
                            inputDone = true
                        } else {
                            codec.queueInputBuffer(ii, 0, n, ex.sampleTime, 0)
                            onProgress(((ex.sampleTime - fromUs).toFloat() / span).coerceIn(0f, 1f))
                            ex.advance()
                        }
                    }
                }
                val oi = codec.dequeueOutputBuffer(info, if (inputDone) 10_000 else 1_000)
                if (oi == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    val of = codec.outputFormat
                    channels = of.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
                    rate = of.getInteger(MediaFormat.KEY_SAMPLE_RATE)
                    floatPcm = of.containsKey(MediaFormat.KEY_PCM_ENCODING) &&
                        of.getInteger(MediaFormat.KEY_PCM_ENCODING) == AudioFormat.ENCODING_PCM_FLOAT
                } else if (oi >= 0) {
                    if (sink == 0L) { sink = Native.pcmNew(out.path, rate); check(sink != 0L) }
                    // keep only [fromUs, toUs): trim the frames before / after, to the sample
                    val frame = channels * (if (floatPcm) 4 else 2)
                    var off = info.offset
                    var size = info.size
                    val t0 = info.presentationTimeUs
                    if (t0 < fromUs) {
                        val skip = ((fromUs - t0) * rate / 1_000_000L * frame).coerceAtMost(size.toLong()).toInt() / frame * frame
                        off += skip; size -= skip
                    }
                    if (toUs != Long.MAX_VALUE) {
                        val start = maxOf(t0, fromUs)
                        val keep = ((toUs - start).coerceAtLeast(0) * rate / 1_000_000L * frame).coerceAtMost(size.toLong()).toInt() / frame * frame
                        size = keep
                    }
                    if (size > 0) check(Native.pcmPush(sink, codec.getOutputBuffer(oi)!!, off, size, floatPcm, channels))
                    codec.releaseOutputBuffer(oi, false)
                    if (info.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM != 0) outputDone = true
                }
            }
        } finally {
            codec.stop(); codec.release(); ex.release()
        }
        if (sink == 0L) { out.writeBytes(ByteArray(0)); return 0 }
        val n = Native.pcmFinish(sink)
        check(n >= 0)
        return n
    }
}
