package com.victorious.pyraclaw

import com.victorious.pyraclaw.data.HubError
import com.victorious.pyraclaw.net.NodeDto
import com.victorious.pyraclaw.net.StatusDto
import com.victorious.pyraclaw.net.TimerDto
import com.victorious.pyraclaw.net.TimersDto
import com.victorious.pyraclaw.widget.WidgetSummary
import com.victorious.pyraclaw.widget.WidgetTone
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class WidgetSummaryTest {
    private val now = 1_800_000_000_000L
    private fun nodes(vararg online: Boolean) = online.mapIndexed { i, on -> NodeDto("n$i", on) }

    @Test fun notPairedSaysSo() {
        val s = WidgetSummary.from(null, null, HubError.NotConfigured, now)
        assertEquals("No hub paired", s.headline)
        assertEquals("Open VictorHub to pair your hub", s.nodes)
        assertEquals(WidgetTone.Idle, s.tone)
    }

    @Test fun unreachableUsesTheErrorTitle() {
        val s = WidgetSummary.from(null, null, HubError.Unreachable("refused"), now)
        assertEquals("Can't reach the hub", s.headline)
        assertEquals(WidgetTone.Bad, s.tone)
        assertEquals("", s.timers)
    }

    @Test fun timeoutWithNoErrorIsUnreachable() {
        val s = WidgetSummary.from(null, null, null, now)
        assertEquals("Can't reach the hub", s.headline)
        assertEquals(WidgetTone.Bad, s.tone)
    }

    @Test fun allNodesOnline() {
        val s = WidgetSummary.from(StatusDto(mqtt = true, nodes = nodes(true, true)), TimersDto(), null, now)
        assertEquals("Hub online", s.headline)
        assertEquals("All 2 nodes online", s.nodes)
        assertEquals("No timers scheduled", s.timers)
        assertEquals(WidgetTone.Good, s.tone)
    }

    @Test fun someNodesDownWarns() {
        val s = WidgetSummary.from(StatusDto(mqtt = true, nodes = nodes(true, false, true)), TimersDto(), null, now)
        assertEquals("2 of 3 nodes online", s.nodes)
        assertEquals(WidgetTone.Warn, s.tone)
    }

    @Test fun noNodeOnlineIsBad() {
        val s = WidgetSummary.from(StatusDto(mqtt = true, nodes = nodes(false)), TimersDto(), null, now)
        assertEquals("0 of 1 nodes online", s.nodes)
        assertEquals(WidgetTone.Bad, s.tone)
    }

    @Test fun mqttDownWarns() {
        val s = WidgetSummary.from(StatusDto(mqtt = false, nodes = nodes(true)), TimersDto(), null, now)
        assertEquals("Hub online, MQTT down", s.headline)
        assertEquals(WidgetTone.Warn, s.tone)
    }

    @Test fun runningTimerWinsOverNext() {
        val t = listOf(
            TimerDto("a", "Charge phone", running = true),
            TimerDto("b", "Lights", next_run = now / 1000.0 + 600),
        )
        val s = WidgetSummary.from(StatusDto(mqtt = true), TimersDto(t), null, now)
        assertEquals("Running: Charge phone", s.timers)
        val two = WidgetSummary.from(StatusDto(mqtt = true), TimersDto(t.map { it.copy(running = true) }), null, now)
        assertEquals("2 timers running", two.timers)
    }

    @Test fun nextTimerIsTheSoonestEnabledOne() {
        val t = listOf(
            TimerDto("a", "Later", next_run = now / 1000.0 + 7200),
            TimerDto("b", "Soon", next_run = now / 1000.0 + 600),
            TimerDto("c", "Off", enabled = false, next_run = now / 1000.0 + 60),
            TimerDto("d", "Past", next_run = now / 1000.0 - 60),
        )
        val s = WidgetSummary.from(StatusDto(mqtt = true), TimersDto(t), null, now)
        assertEquals("Next: Soon in 10 min", s.timers)
    }

    @Test fun timersMissingSaysSo() {
        val s = WidgetSummary.from(StatusDto(mqtt = true), null, null, now)
        assertEquals("Timers unavailable", s.timers)
        assertTrue(s.updated.startsWith("Updated "))
    }
}
