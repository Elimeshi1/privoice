package com.eli.transcriber

object Native {
    init { System.loadLibrary("transcriber_jni") }

    /** Uncompressed model bytes; the calling thread is pinned to the big cores. 0 on failure. */
    external fun load(asr: ByteArray, vad: ByteArray, para: ByteArray?): Long
    external fun free(models: Long)
    /** The model's language codes, comma-separated. */
    external fun langs(models: Long): String?
    external fun fileNew(models: Long, pcm: FloatArray, langs: String, beam: Int): Long
    external fun fileNext(job: Long): String?
    external fun fileProgress(job: Long): Float
    external fun fileLang(job: Long): String?
    external fun fileFree(job: Long)

    /** tinylid (spoken language ID). */
    external fun lidLoad(model: ByteArray): Long
    external fun lidFree(lid: Long)
    /** "code:p,code:p,..." top 8, from up to [sec] seconds of speech. */
    external fun lidDetect(lid: Long, pcm: FloatArray, sec: Float): String?
}
