package com.eli.transcriber

import android.content.Context
import android.os.SystemClock
import android.util.Log

/** Debug builds: seed transcripts and time the list and search queries (adb ... --ei seed N). */
object Bench {
    fun run(ctx: Context, n: Int) {
        if (n > 0) {
            val t = SystemClock.elapsedRealtime()
            Store.seed(ctx, n)
            Log.i("Bench", "seeded $n in ${SystemClock.elapsedRealtime() - t} ms")
        }
        for (q in listOf("", "תל אביב", "budget", "zzz-not-there")) {
            val t = SystemClock.elapsedRealtime()
            val rows = Store.list(ctx, q)
            Log.i("Bench", "list('$q') -> ${rows.size} rows in ${SystemClock.elapsedRealtime() - t} ms")
        }
    }
}
