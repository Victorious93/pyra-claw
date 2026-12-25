package com.victorious.pyraclaw.widget

import com.victorious.pyraclaw.data.HubError
import com.victorious.pyraclaw.net.StatusDto
import com.victorious.pyraclaw.net.TimersDto
import com.victorious.pyraclaw.ui.Fmt

/** How the home-screen widget's dot is coloured. */
enum class WidgetTone { Good, Warn, Bad, Idle }

/**
 * What the home-screen widget shows, worked out from one read of `/api/status` and `/api/timers`.
 * Pure so it can be unit tested; [HubWidgetProvider] only puts these strings on screen.
 */
data class WidgetSummary(
    val headline: String,
    val nodes: String,
    val timers: String,
    val updated: String,
    val tone: WidgetTone,
) {
    companion object {
        fun from(
            status: StatusDto?,
            timers: TimersDto?,
            error: HubError?,
            nowMs: Long,
        ): WidgetSummary {
            val updated = "Updated ${Fmt.clockShort(nowMs)}"
            if (error is HubError.NotConfigured) {
                return WidgetSummary("No hub paired", "Open Pyra Claw to pair your hub", "", updated, WidgetTone.Idle)
            }
            if (status == null) {
                return WidgetSummary(
                    error?.title ?: "Can't reach the hub",
                    "Tap refresh to try again",
                    "",
                    updated,
                    WidgetTone.Bad,
                )
            }
            val online = status.nodes.count { it.online }
            val total = status.nodes.size
            val nodes =
                when {
                    total == 0 -> "No nodes yet"
                    online == total -> "All $total node${if (total == 1) "" else "s"} online"
                    else -> "$online of $total nodes online"
                }
            val list = timers?.timers.orEmpty()
            val running = list.filter { it.running }
            val next =
                list.filter { it.enabled && !it.running && (it.next_run ?: 0.0) > nowMs / 1000.0 }
                    .minByOrNull { it.next_run ?: Double.MAX_VALUE }
            val timerLine =
                when {
                    running.size == 1 -> "Running: ${running[0].name}"
                    running.size > 1 -> "${running.size} timers running"
                    next != null -> "Next: ${next.name} ${Fmt.relative(next.next_run, nowMs)}"
                    timers == null -> "Timers unavailable"
                    else -> "No timers scheduled"
                }
            val tone =
                when {
                    total > 0 && online == 0 -> WidgetTone.Bad
                    online < total || !status.mqtt -> WidgetTone.Warn
                    else -> WidgetTone.Good
                }
            val headline = if (status.mqtt) "Hub online" else "Hub online, MQTT down"
            return WidgetSummary(headline, nodes, timerLine, updated, tone)
        }
    }
}
