package com.victorious.pyraclaw.ui.components

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import com.victorious.pyraclaw.ui.theme.Neon

// A user-established SSH forward. Never put pairing addresses or credentials in this link.
private const val VIEWER_URL = "http://127.0.0.1:8788/"

@Composable
fun VictorServerLink() {
    var show by rememberSaveable { mutableStateOf(false) }
    var error by rememberSaveable { mutableStateOf(false) }
    val browser = LocalUriHandler.current
    OutlinedButton(
        onClick = { error = false; show = true },
        modifier = Modifier.fillMaxWidth().testTag("victorServer"),
    ) { Text("VictorServer · View fleet") }
    if (!show) return

    AlertDialog(
        onDismissRequest = { show = false },
        title = { Text("VictorLinux Server") },
        text = {
            Column(
                Modifier.verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Text("This read-only dashboard uses your own SSH tunnel. No hub token is needed.")
                Text("1. Start victorhub web on the server. Add --fleet-dir with the coordinator directory to see paired devices.")
                Text("2. In VictorSuite or another terminal, replace username and pi-host with your trusted SSH login and host. Keep the tunnel open.")
                SelectionContainer {
                    Text(
                        "ssh -N -L 127.0.0.1:8788:127.0.0.1:8788 username@pi-host",
                        fontFamily = FontFamily.Monospace, color = Neon.Cyan,
                    )
                }
                Text("3. Verify the tunnel started before opening $VIEWER_URL in your browser. Stop it with Ctrl+C when done.")
                if (error) Text("No browser could open the dashboard.", color = Neon.Amber)
            }
        },
        confirmButton = {
            TextButton(onClick = {
                try {
                    browser.openUri(VIEWER_URL)
                    show = false
                } catch (_: IllegalArgumentException) {
                    error = true
                } catch (_: SecurityException) {
                    error = true
                }
            }) { Text("Open dashboard") }
        },
        dismissButton = { TextButton(onClick = { show = false }) { Text("Close") } },
    )
}
