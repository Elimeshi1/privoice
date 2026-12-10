package com.eli.transcriber

object Native {
    init { System.loadLibrary("transcriber_jni") }

    /** Uncompressed model bytes; the calling thread is pinned to the big cores. 0 on failure. */
    external fun load(asr: ByteArray, vad: ByteArray, para: ByteArray?): Long
    external fun free(models: Long)
    /** The model's language codes, comma-separated. */
    external fun langs(models: Long): String?
    external fun fileNew(models: Long, pcm: FloatArray, langs: String, beam: Int): Long
    /** 16-bit LE mono 16 kHz PCM file: [count] samples from [offset]. */
    external fun fileNewFromPcm(models: Long, path: String, offset: Long, count: Long, langs: String, beam: Int): Long
    /** Next piece's words as JSON [{"t","s","e","j"}], or null at the end. */
    external fun fileNext(job: Long): String?
    external fun fileProgress(job: Long): Float
    external fun fileLang(job: Long): String?
    external fun fileFree(job: Long)

    /** Threads per session (0 = default). Call only while no session runs. */
    external fun setThreads(models: Long, n: Int)
    /** The calling thread may run on any core. */
    external fun unpin()

    /** Decoded audio -> mono 16 kHz int16 LE file (downmix + resample natively). */
    external fun pcmNew(path: String, rate: Int): Long
    /** [buf] must be direct (a MediaCodec output buffer). */
    external fun pcmPush(sink: Long, buf: java.nio.ByteBuffer, offset: Int, size: Int, float: Boolean, channels: Int): Boolean
    /** Closes; samples written, or -1. */
    external fun pcmFinish(sink: Long): Long

    /** tinylid (spoken language ID). */
    external fun lidLoad(model: ByteArray): Long
    external fun lidFree(lid: Long)
    /** "code:p,code:p,..." top 8, from up to [sec] seconds of speech. */
    external fun lidDetect(lid: Long, pcm: FloatArray, sec: Float): String?
}
