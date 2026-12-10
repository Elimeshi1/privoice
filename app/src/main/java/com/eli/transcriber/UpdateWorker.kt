package com.eli.transcriber

import android.content.Context
import android.util.Log
import androidx.work.Constraints
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.Worker
import androidx.work.WorkerParameters
import java.util.concurrent.TimeUnit

/** Daily, on Wi-Fi: new languages from the tinyasr repository, and new versions of what is already on the phone. */
class UpdateWorker(ctx: Context, params: WorkerParameters) : Worker(ctx, params) {
    override fun doWork(): Result {
        val ctx = applicationContext
        Catalog.refresh(ctx, maxAgeMs = 0)
        Updates.updateInstalled(ctx)
        return Result.success()
    }

    companion object {
        fun schedule(ctx: Context) {
            val req = PeriodicWorkRequestBuilder<UpdateWorker>(1, TimeUnit.DAYS)
                .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.UNMETERED).setRequiresBatteryNotLow(true).build())
                .build()
            WorkManager.getInstance(ctx).enqueueUniquePeriodicWork("updates", ExistingPeriodicWorkPolicy.KEEP, req)
        }
    }
}

object Updates {
    private const val TAG = "Transcriber"

    fun validModel(ctx: Context): (ByteArray) -> Boolean = { b ->
        val h = Native.load(b, ModelStore.bytes(ctx, "silero_vad.onnx"), null)
        (h != 0L).also { if (it) Native.free(h) }
    }

    val validLid: (ByteArray) -> Boolean = { b -> Native.lidLoad(b).let { h -> (h != 0L).also { if (it) Native.lidFree(h) } } }

    /** Language ID model and installed recognizers whose file changed upstream; failures keep the old file. */
    fun updateInstalled(ctx: Context) {
        Catalog.item(ctx, "tinylid.bin.gz")?.let { it ->
            if (ModelStore.installedSha(ctx, "tinylid.bin") != it.sha && !ModelStore.isIncompatible(ctx, "tinylid.bin", it.sha))
                runCatching { ModelStore.download(ctx, "tinylid.bin", it, validLid) {} ; AppState.modelsVersion.value++ }
                    .onFailure { e -> Log.w(TAG, "tinylid update", e) }
        }
        for (m in Catalog.models(ctx).filter { ModelStore.hasUpdate(ctx, it) && !ModelStore.isIncompatible(ctx, it.file, it.sha) }) {
            val item = Catalog.item(ctx, m.file + ".gz") ?: continue
            runCatching {
                ModelStore.download(ctx, m.file, item, validModel(ctx)) { p -> AppState.downloads.value = AppState.downloads.value + (m.file to p) }
                AppState.modelsVersion.value++
            }.onFailure { e -> Log.w(TAG, "update ${m.file}", e) }
            AppState.downloads.value = AppState.downloads.value - m.file
        }
    }
}
