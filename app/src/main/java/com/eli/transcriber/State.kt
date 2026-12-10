package com.eli.transcriber

import kotlinx.coroutines.flow.MutableStateFlow

data class JobStatus(val title: String, val detail: String? = null, val progress: Float = -1f)

/** Live state shared between the service and the UI (same process). */
object AppState {
    val job = MutableStateFlow<JobStatus?>(null)
    val downloads = MutableStateFlow<Map<String, Float>>(emptyMap())
    val storeVersion = MutableStateFlow(0)
}
