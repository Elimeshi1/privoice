package com.eli.transcriber

import android.app.Activity
import android.view.View
import android.view.WindowInsets

fun Activity.dp(v: Int) = (v * resources.displayMetrics.density).toInt()

/** Pad a root view by the system bars (edge-to-edge is enforced from targetSdk 35). */
fun Activity.fitBars(root: View, pad: Int) {
    actionBar?.hide()
    root.setOnApplyWindowInsetsListener { v, ins ->
        val b = ins.getInsets(WindowInsets.Type.systemBars() or WindowInsets.Type.ime())
        v.setPadding(b.left + pad, b.top + pad, b.right + pad, b.bottom + pad)
        ins
    }
}
