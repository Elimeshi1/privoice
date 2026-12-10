package com.eli.transcriber

import android.content.Context
import android.media.AudioFormat
import android.media.MediaCodec
import android.media.MediaExtractor
import android.media.MediaFormat
import android.net.Uri
import java.nio.ByteOrder
import kotlin.math.PI
import kotlin.math.ceil
import kotlin.math.cos
import kotlin.math.min
import kotlin.math.sin

/** Any audio/video file the platform can decode -> mono float PCM at 16 kHz. */
object AudioDecoder {
    const val RATE = 16000

    class Result(val pcm: FloatArray) { val seconds get() = pcm.size / RATE.toFloat() }

    fun decode(ctx: Context, uri: Uri, onProgress: (Float) -> Unit): Result {
        val ex = MediaExtractor()
        ex.setDataSource(ctx, uri, null)
        var track = -1
        for (i in 0 until ex.trackCount) {
            if (ex.getTrackFormat(i).getString(MediaFormat.KEY_MIME)?.startsWith("audio/") == true) { track = i; break }
        }
        require(track >= 0) { ctx.getString(R.string.no_audio_track) }
        ex.selectTrack(track)
        val fmt = ex.getTrackFormat(track)
        val mime = fmt.getString(MediaFormat.KEY_MIME)!!
        val durUs = if (fmt.containsKey(MediaFormat.KEY_DURATION)) fmt.getLong(MediaFormat.KEY_DURATION) else 0L
        var rate = fmt.getInteger(MediaFormat.KEY_SAMPLE_RATE)
        var channels = fmt.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
        var floatPcm = false

        val codec = MediaCodec.createDecoderByType(mime)
        codec.configure(fmt, null, null, 0)
        codec.start()
        val out = FloatBuf()
        val info = MediaCodec.BufferInfo()
        var inputDone = false
        var outputDone = false
        try {
            while (!outputDone) {
                if (!inputDone) {
                    val ii = codec.dequeueInputBuffer(10_000)
                    if (ii >= 0) {
                        val buf = codec.getInputBuffer(ii)!!
                        val n = ex.readSampleData(buf, 0)
                        if (n < 0) {
                            codec.queueInputBuffer(ii, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM)
                            inputDone = true
                        } else {
                            codec.queueInputBuffer(ii, 0, n, ex.sampleTime, 0)
                            if (durUs > 0) onProgress((ex.sampleTime.toFloat() / durUs).coerceIn(0f, 1f))
                            ex.advance()
                        }
                    }
                }
                val oi = codec.dequeueOutputBuffer(info, 10_000)
                if (oi == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    val of = codec.outputFormat
                    rate = of.getInteger(MediaFormat.KEY_SAMPLE_RATE)
                    channels = of.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
                    floatPcm = of.containsKey(MediaFormat.KEY_PCM_ENCODING) &&
                        of.getInteger(MediaFormat.KEY_PCM_ENCODING) == AudioFormat.ENCODING_PCM_FLOAT
                } else if (oi >= 0) {
                    val buf = codec.getOutputBuffer(oi)!!.order(ByteOrder.nativeOrder())
                    buf.position(info.offset); buf.limit(info.offset + info.size)
                    if (floatPcm) {
                        val fb = buf.asFloatBuffer()
                        val frames = fb.remaining() / channels
                        for (f in 0 until frames) {
                            var s = 0f
                            for (c in 0 until channels) s += fb.get()
                            out.add(s / channels)
                        }
                    } else {
                        val sb = buf.asShortBuffer()
                        val frames = sb.remaining() / channels
                        for (f in 0 until frames) {
                            var s = 0
                            for (c in 0 until channels) s += sb.get()
                            out.add(s / (32768f * channels))
                        }
                    }
                    codec.releaseOutputBuffer(oi, false)
                    if (info.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM != 0) outputDone = true
                }
            }
        } finally {
            codec.stop(); codec.release(); ex.release()
        }
        return Result(resample(out.toArray(), rate, RATE))
    }

    private class FloatBuf {
        var a = FloatArray(1 shl 16); var n = 0
        fun add(v: Float) { if (n == a.size) a = a.copyOf(a.size * 2); a[n++] = v }
        fun toArray() = a.copyOf(n)
    }

    private tailrec fun gcd(a: Int, b: Int): Int = if (b == 0) a else gcd(b, a % b)

    /** Polyphase windowed-sinc resampler (anti-aliased when downsampling). */
    fun resample(x: FloatArray, inRate: Int, outRate: Int): FloatArray {
        if (inRate == outRate || x.isEmpty()) return x
        val g = gcd(inRate, outRate)
        val up = outRate / g      // L phases
        val down = inRate / g     // M
        val ratio = outRate.toDouble() / inRate
        val cutoff = min(1.0, ratio) * 0.92
        val half = ceil(12.0 / min(1.0, ratio)).toInt()
        val taps = 2 * half
        // table[p][k]: weight of input (base - half + 1 + k) for output phase p/up
        val table = Array(up) { p ->
            val frac = p.toDouble() / up
            val w = DoubleArray(taps) { k ->
                val d = frac - (k - half + 1)
                val sinc = if (d == 0.0) 1.0 else sin(PI * cutoff * d) / (PI * cutoff * d)
                val win = 0.5 + 0.5 * cos(PI * d / half)
                if (kotlin.math.abs(d) >= half) 0.0 else sinc * win
            }
            val sum = w.sum()
            FloatArray(taps) { (w[it] / sum).toFloat() }
        }
        val n = (x.size.toLong() * up / down).toInt()
        val y = FloatArray(n)
        for (i in 0 until n) {
            val pos = i.toLong() * down
            val base = (pos / up).toInt()
            val t = table[(pos % up).toInt()]
            var acc = 0f
            val start = base - half + 1
            for (k in 0 until taps) {
                val j = start + k
                if (j >= 0 && j < x.size) acc += x[j] * t[k]
            }
            y[i] = acc
        }
        return y
    }
}
