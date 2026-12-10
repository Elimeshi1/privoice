package com.eli.transcriber

object Native {
    init { System.loadLibrary("transcriber_jni") }

    /** Uncompressed model bytes; call on the worker thread (it pins itself to the big cores). 0 on failure. */
    external fun load(asr: ByteArray, vad: ByteArray, para: ByteArray?): Long
    external fun fileNew(models: Long, pcm: FloatArray, langs: String, beam: Int): Long
    external fun fileNext(job: Long): String?
    external fun fileProgress(job: Long): Float
    external fun fileFree(job: Long)
}
