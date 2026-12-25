package com.victorious.pyraclaw.widget

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.widget.RemoteViews
import com.victorious.pyraclaw.MainActivity
import com.victorious.pyraclaw.R
import com.victorious.pyraclaw.container
import com.victorious.pyraclaw.data.HubResult
import com.victorious.pyraclaw.data.errorOrNull
import com.victorious.pyraclaw.data.getOrNull
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.coroutines.withTimeoutOrNull

/**
 * Home-screen dashboard: hub state, nodes online, and the running or next timer. Reads the paired
 * hub with the app's own client and token (no new permission). Refreshes when added, every 30
 * minutes (Android's shortest widget period), and when you tap its refresh button. Tapping the
 * rest opens the app. It shows status only; commands stay in the app with their approvals.
 */
class HubWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, manager: AppWidgetManager, ids: IntArray) {
        refresh(context, ids)
    }

    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action == ACTION_REFRESH) {
            val manager = AppWidgetManager.getInstance(context)
            refresh(context, manager.getAppWidgetIds(ComponentName(context, HubWidgetProvider::class.java)))
            return
        }
        super.onReceive(context, intent)
    }

    private fun refresh(context: Context, ids: IntArray) {
        if (ids.isEmpty()) return
        val app = context.applicationContext
        val manager = AppWidgetManager.getInstance(app)
        ids.forEach { manager.updateAppWidget(it, views(app, null)) }
        val pending = goAsync()
        scope.launch {
            try {
                val repo = app.container.repository
                val summary =
                    withTimeoutOrNull(TIMEOUT_MS) {
                        val status = repo.status()
                        val timers = if (status is HubResult.Ok) repo.timers().getOrNull() else null
                        WidgetSummary.from(status.getOrNull(), timers, status.errorOrNull(), System.currentTimeMillis())
                    } ?: WidgetSummary.from(null, null, null, System.currentTimeMillis())
                ids.forEach { manager.updateAppWidget(it, views(app, summary)) }
            } finally {
                pending.finish()
            }
        }
    }

    companion object {
        const val ACTION_REFRESH = "com.victorious.pyraclaw.widget.REFRESH"

        // goAsync allows about 10 s; leave room to draw the result.
        private const val TIMEOUT_MS = 8_000L
        private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

        /** Asks every placed widget to read the hub again, for example after pairing. */
        fun requestUpdate(context: Context) {
            context.sendBroadcast(Intent(context, HubWidgetProvider::class.java).setAction(ACTION_REFRESH))
        }

        /** [summary] null means a read is under way. */
        internal fun views(context: Context, summary: WidgetSummary?): RemoteViews {
            val v = RemoteViews(context.packageName, R.layout.widget_hub)
            if (summary == null) {
                v.setTextViewText(R.id.widget_updated, context.getString(R.string.widget_checking))
            } else {
                v.setTextViewText(R.id.widget_headline, summary.headline)
                v.setTextViewText(R.id.widget_nodes, summary.nodes)
                v.setTextViewText(R.id.widget_timers, summary.timers)
                v.setViewVisibility(R.id.widget_timers, if (summary.timers.isBlank()) android.view.View.GONE else android.view.View.VISIBLE)
                v.setTextViewText(R.id.widget_updated, summary.updated)
                v.setTextColor(
                    R.id.widget_dot,
                    when (summary.tone) {
                        WidgetTone.Good -> 0xFF00E5FF.toInt()
                        WidgetTone.Warn -> 0xFFFFC107.toInt()
                        WidgetTone.Bad -> 0xFFFF2BD6.toInt()
                        WidgetTone.Idle -> 0xFF8A93A6.toInt()
                    },
                )
            }
            val flags = PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            v.setOnClickPendingIntent(
                R.id.widget_root,
                PendingIntent.getActivity(context, 0, Intent(context, MainActivity::class.java), flags),
            )
            v.setOnClickPendingIntent(
                R.id.widget_refresh,
                PendingIntent.getBroadcast(
                    context,
                    1,
                    Intent(context, HubWidgetProvider::class.java).setAction(ACTION_REFRESH),
                    flags,
                ),
            )
            return v
        }
    }
}
