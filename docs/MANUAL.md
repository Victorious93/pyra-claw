# VictorHub manual

VictorHub is the new display name for Pyra Claw. Existing IDs and discovery names
are unchanged. For a read-only view without hardware pairing, select
**VictorServer · View fleet** on the pairing screen or dashboard. Follow
[the tunnel instructions](VICTORHUB.md) and select **Open dashboard**.
Verify the tunnel started before opening it. The viewer on 8788 has no power
controls. The standalone API on 8787 still requires its own token.

<p align="center"><img src="../assets/logo.png" width="160" alt="VictorHub"></p>

> ⚠️ **CONCEPT / UNTESTED.** v0.1 is a scaffold. Nothing in it has been tested on real hardware yet. Check every wiring step with a multimeter before you connect it to a PC.

## 1. Overview
VictorHub is a command hub built on a Raspberry Pi 5. You control it from an Android phone over USB-C OTG tethering or Wi-Fi. The hub relays commands over MQTT to ESP32 nodes. The first node, **esp32-wake**, can turn on Victorious's PC in two ways:
- **Wake-on-LAN** (sent by both the hub and the node), and
- an opto-isolated **PC817** pulse across the motherboard **PWR_SW** header (~300 ms, hard-capped in firmware, approval-gated).

The Android app (**VictorHub**) works on its own. It also registers as a droidcommand-AI `EXTERNAL_NODE` and accepts `remote.command` / `macro.step` envelopes.

## 2. Architecture
```mermaid
flowchart LR
  Phone["Android: VictorHub app\n(droidcommand-AI EXTERNAL_NODE)"] -- "REST + WS :8787\nUSB tether / Wi-Fi" --> Hub
  subgraph Pi5["Raspberry Pi 5"]
    Hub["pyra-hub (FastAPI)\nauth · queue · audit · approval gate"] <--> MQ[(Mosquitto)]
  end
  MQ <-- "pyra/node/<id>/cmd|status|heartbeat" --> ESP["ESP32 esp32-wake"]
  Hub -- "WOL magic packet" --> PC
  ESP -- "WOL broadcast" --> PC["Victorious's PC"]
  ESP -- "GPIO26 → PC817 → PWR_SW" --> PC
```
![Architecture](../assets/visuals/05a_architecture.png)

## 3. Hardware BOM
| Qty | Part | Notes |
|---|---|---|
| 1 | Raspberry Pi 5 (4 GB+) | Official 27 W USB-C PSU, Active Cooler |
| 1 | microSD 32 GB+ | Raspberry Pi OS Bookworm 64-bit |
| 1 | ESP32 DevKitC (WROOM-32) | wake node |
| 1 | PC817 optocoupler (DIP or breakout) | isolates ESP32 from motherboard |
| 1 | 330 Ω resistor | ESP32 GPIO26 → PC817 LED current limit (~8 mA) |
| 1 | Dupont leads + 2-pin header splitter | to share PWR_SW with the case button |
| 1 | USB-C cable (data) | phone ↔ Pi tethering |
| opt | 3D-printed cases | see [CASES.md](CASES.md) |

## 4. Wiring ⚠️ CONCEPT / UNTESTED
![Wiring](../assets/visuals/05b_wiring.png)

| From | To | Notes |
|---|---|---|
| ESP32 GPIO26 | 330 Ω → PC817 pin 1 (anode) | |
| ESP32 GND | PC817 pin 2 (cathode) | |
| PC817 pin 4 (collector) | PWR_SW **+** (pin with higher voltage, ~3.3–5 V) | **Measure first** |
| PC817 pin 3 (emitter) | PWR_SW **−** (ground side) | |
| Case power button | same PWR_SW pins via splitter | button keeps working |

> ⚠️ **UNTESTED:** If the polarity is wrong, the pulse won't trigger. It won't damage anything because the opto isolates the ESP32, but check it before you rely on it. Never connect the ESP32 directly to the motherboard header. Keep the ESP32 and the PC on separate grounds. The opto is what provides the isolation.

> ⚠️ A press longer than ~4 s force-powers-off most PCs. The firmware caps a pulse at **300 ms** and enforces a **5 s cooldown**.

### 4.1 USB power channels (firmware 0.4, `esp32_relay`) ⚠️ CONCEPT / UNTESTED
![USB power wiring](img/usb-power-wiring.png)

One switch per phone/USB line, driven by a GPIO listed in the node's `usb_pins` key (e.g. `usb_pins=27,32,33` → channels 0, 1, 2). Only the 5 V (VBUS) wire is switched; GND and the data lines go straight through.

| From | To | Notes |
|---|---|---|
| ESP32 GPIO (27/32/33) | 1 kΩ → NPN base (2N2222/BC547) or 2N7000 gate | 10 kΩ from base/gate to GND keeps the line **off** while the ESP32 resets |
| NPN collector | P-MOSFET gate (AO3401 or similar logic-level, ≥ 2 A) | 10 kΩ gate → source pull-up |
| NPN emitter | common GND | |
| P-MOSFET source | +5 V supply (≥ 2.5 A per phone) | add a polyfuse per line |
| P-MOSFET drain | USB port VBUS | |
| 5 V supply GND | ESP32 GND, USB GND | **common ground is required** |

Relay alternative: one 5 V relay module per channel (COM = +5 V, NO = VBUS), driven through the same NPN stage, with a flyback diode. Never drive a coil or MOSFET gate straight from a GPIO.

- **Safe GPIOs:** 27, 32, 33 (recommended), 25, 13, 4, 18, 19, 21, 22, 23. Never 0, 2, 5, 12, 15 (strapping), 6–11 (flash), 34–39 (input only), 1/3 (serial), 14, 16/17 or 26 (pulse). Full table in [PROVISIONING.md](PROVISIONING.md). The firmware and `provision.py` reject the others. [Certain]
- **Boot state:** each channel returns to its last saved state (NVS); a fresh node starts with every channel **on**. [Certain, from code]
- **Switching on** is unsigned. **Switching off** must carry the hub's HMAC signature (PROTOCOL.md v0.4) and needs NTP time on the node. [Certain, from code]
- Cutting VBUS stops charging. A phone with a battery keeps running. [Certain]
- Values above are typical, not tested here [Likely]; check your MOSFET's datasheet for V<sub>GS(th)</sub> and R<sub>DS(on)</sub> at −5 V.

## 5. Install
![Setup](../assets/visuals/05c_setup_steps.png)
1. **Pi:** Flash Bookworm 64-bit, then `git clone` this repo and run `sudo ./hub/install.sh`. Save the printed token. The installer (safe to re-run; it never overwrites existing secrets):
   - configures Mosquitto for the network (`/etc/mosquitto/conf.d/pyra-claw.conf`: `listener 1883`, `allow_anonymous false`, password file `/etc/mosquitto/pyra-claw.passwd`) and creates MQTT users `pyra-hub` and `pyra-node`;
   - writes the hub's MQTT login and the node `hub_token` into `config.toml`, and a root-only copy of the node secrets to `/etc/pyra-claw/node-credentials`;
   - advertises the hub over mDNS (avahi `/etc/avahi/services/pyra-hub.service`: `_pyra-hub._tcp` and `_http._tcp` on 8787) so the app's **Scan** can find it;
   - sets up **chrony** as the NTP server for the same subnets (`/etc/chrony/conf.d/pyra-claw.conf`: one `allow <subnet>` per subnet plus `local stratum 10 orphan`, so it keeps serving the Pi's own clock with no internet). The ESP32 asks the Pi for time first, so signed pulses work offline and over USB-only links. Skip with `--no-ntp` (or `PYRA_NO_NTP=1`). Installing chrony replaces `systemd-timesyncd`. [Likely: Debian packaging]
   - enables **ufw** (default on): allows SSH (`22/tcp`, or `PYRA_SSH_PORT`) first, then `8787/tcp`, `1883/tcp`, NTP `123/udp` and mDNS `5353/udp` only from the Pi's directly connected subnets (LAN, USB tether), denies other inbound. Override the subnets with `--allow-from "192.168.1.0/24 192.168.42.0/24"` (or `PYRA_ALLOW_FROM`), or skip the firewall with `--no-ufw` (or `PYRA_NO_UFW=1`). If the USB tether comes up after install, re-run with `--allow-from` including its subnet. Edit `/etc/pyra-claw/config.toml` and set `pc.mac`, then run `sudo systemctl restart pyra-hub`.
2. **PC:** Enable Wake-on-LAN in BIOS/UEFI and in the NIC driver (Windows: *Wake on Magic Packet*). Turn off Fast Startup if WOL from S5 fails.
3. **ESP32:** Flash once with `pio run -t upload` (from `firmware/esp32-wake`). Then provision Wi-Fi, the hub IP, the PC MAC, and the MQTT login and `hub_token` from `/etc/pyra-claw/node-credentials` over USB serial, no rebuild needed: `python tools/provision.py /dev/ttyUSB0 provision ssid=... pass=... broker=192.168.4.1 pc_mac=AA:BB:CC:DD:EE:FF mqtt_user=pyra-node mqtt_pass=... hub_token=... wake_token=...`, then `... reboot`. The node gets NTP time from the Pi first (the `ntp` key, default the `broker` host), then from the internet; it refuses signed commands until its clock is set. Add `usb_pins=27,32,33` if you wired USB power channels (section 4.1). The node accepts commands for 10 s after boot, or any time while no Wi-Fi SSID is set. See [PROVISIONING.md](PROVISIONING.md) (UNTESTED ON HARDWARE). Alternatively, copy `include/config.example.h` to `config.h` for compile-time defaults; provisioned values override them.
   - **Firmware size:** 0.4.0 uses about **90.8 %** of the default 1.25 MB app partition (`pio run`, Nov 2026). If a future build no longer fits, add `board_build.partitions = min_spiffs.csv` to `platformio.ini` (1.9 MB app slots, keeps OTA, shrinks SPIFFS, which this firmware doesn't use). Changing the partition table needs one full USB flash (`pio run -t erase -t upload`) and wipes NVS, so re-provision afterwards. [Likely]
4. **Phone:** Install the APK from the CI artifact (v0.4.0+ is signed with a fixed debug key; check signing compatibility before replacing a legacy build, since uninstalling removes local settings). Turn on USB tethering (Pi usually reaches it via `usb0`) or join the same Wi-Fi. On first launch the app opens **Pair your hub**: press **Scan** or type the address, paste `auth_token` from `/etc/pyra-claw/config.toml`, press **Test connection**, then **Save**.

## 6. Usage: the Android app (v0.5) ⚠️ NOT YET TESTED ON A REAL PHONE + HUB
Screenshots below are real renders of the app's Compose code with sample data (Robolectric), not photos of a phone talking to a real hub.

| | | |
|---|---|---|
| ![Dashboard](img/app/02-dashboard.png) | ![Approval](img/app/04-approval-countdown.png) | ![Timers](img/app/06-timers.png) |

Six tabs at the bottom. The same manual is inside the app under **Help** (searchable).

- **Pairing (first launch, or Settings > Change hub):** Scan (mDNS `_pyra-hub._tcp` / `_http._tcp` named pyra*, plus probes of 192.168.42.1, pyra.local, pyra-hub.local, raspberrypi.local), or type the URL (`http://` and `:8787` are added if missing). Test connection checks `GET /health` (address) then `GET /api/status` (token) and says which one failed. The token is stored encrypted with an Android Keystore AES-GCM key; a v0.3 plaintext token is migrated and deleted.
- **Dashboard:** live hub link over `/ws` with a status pill (Live / Connecting / Offline with retry countdown / Token rejected) and automatic reconnect (1 s → 30 s backoff). Big **WAKE PC** button with haptics and a result line (bytes sent, ESP32 relay yes/no; the hub cannot confirm the PC booted). A **VIA HUB** / **DIRECT · ESP32** tag on the Wake card shows where the next wake goes (6.1). Quick actions: Power button, Devices, Timers, Refresh. Running timers with progress, one-tap Manual timers, and ESP32 node cards (online/offline, last seen, IP, firmware, RSSI, NTP sync).
- **Approvals (Power button, device Power off):** a bottom sheet. Hold the magenta bar 1.5 s → the app calls `POST /api/approve/<command>` → a 30 s countdown ring → **Send** calls `POST /api/command` with the single-use token. If it expires, nothing is sent.
- **Devices:** the PC (Wake, Power) and every `[devices.<id>]` on the hub with its backends. Charge on/off and Power on run directly; Power off goes through the approval sheet.
- **Timers:** cards with schedule, next run (absolute and relative), step list, live progress, last result, armed badge, enable switch, run/edit/delete. The full-screen editor has repeat chips (Once/Daily/Weekly/Manual), a dark time picker and date picker, day chips with Weekdays/Weekends/Every day, and a step builder with drag-to-reorder (plus up/down buttons), action and device dropdowns and a wait stepper. Saving a timer with gated steps asks you to hold-to-confirm, then requests `timer.arm` (see 11.1).
- **Activity:** the hub audit log (`GET /api/audit`) grouped by day, with filters (All, Commands, Approvals, Problems, Timers) and search; a second view shows this phone's background-link log.
- **Settings:** hub URL, token status, hub version, Test, Change hub, Forget; **Direct ESP32** (address + wake_token, Save & test, Remove; see 6.1); Background link switch with battery-optimization and notification shortcuts; theme info; droidcommand-AI node info; About (version, package, protocol).
- Every screen has loading, empty and error states and pull-to-refresh. Hub errors are mapped to plain messages (401 token, 403 approval, 409 busy, 502 device backend, 503 not configured, unreachable, timeout).

### 6.1 Direct ESP32 mode (app 0.5, no Pi) ⚠️ UNTESTED ON HARDWARE
| | |
|---|---|
| ![Direct mode dashboard](img/app/11-dashboard-direct-esp32.png) | ![Direct ESP32 settings](img/app/12-settings-direct-esp32.png) |

A fallback for **Wake PC only**, for when the Pi hub is off or unreachable.
- **Set up:** Settings > Direct ESP32. Address `pyra-<node_id>.local` or the node's IP (port 80 is assumed), and the node's **`wake_token`** (`NODE_WAKE_TOKEN` in `/etc/pyra-claw/node-credentials`, provisioned with `provision.py ... wake_token=...`, firmware 0.4+, ≥ 16 chars). **Save & test** stores the token encrypted with the Android Keystore key and calls `GET /health` on the node.
- **When it kicks in:** Wake PC always tries the hub first. If the hub is **unreachable or times out**, the app sends `POST /wake` with `Authorization: Bearer <wake_token>` to the ESP32. Once the hub is known to be down (failed refresh), the dashboard shows a magenta **DIRECT ESP32 MODE** banner with the node's health (online, firmware, NTP) and Wake goes straight to the ESP32 without waiting for another hub timeout. Hub refusals (401, 403, 5xx) are shown as errors and **never** fall back.
- **Errors:** `401` wrong wake_token, `429` one wake per 10 s, `503` node has no token, unreachable = phone not on the node's network. Nothing can confirm the PC booted.
- **Power button stays hub-only, on purpose.** The node's `POST /pulse` only takes commands HMAC-signed with `hub_token`. Signing on the phone would mean storing that key on the phone, and it would skip the hub's 30 s approval and the audit log. If the phone or its backup leaked, someone could hold the PC's power button. A wake is harmless; a forced power-off isn't. So the app never asks for `hub_token`, and the wake_token it stores can't sign anything. [Certain, from code]
- Plain HTTP on the LAN: the wake_token is visible to anyone sniffing that network. Use a trusted network. [Certain]
- Devices, timers and the Activity log need the hub; they show the usual "Can't reach the hub" error in direct mode.

### 6.2 Home-screen widget ⚠️ NOT YET TESTED ON A REAL PHONE + HUB
A dashboard you can put on the home screen: long-press the home screen > Widgets > **VictorHub** (4 × 2, resizable).
- **Shows:** a status dot and headline (**Hub online**, **Hub online, MQTT down**, **Can't reach the hub** or **No hub paired**), how many ESP32 nodes are online, the running timer (or how many are running) or else the next enabled timer with how long until it runs, and the time of the last read.
- **Dot colour:** cyan when everything is up, amber when some nodes or MQTT are down, magenta when the hub or every node is down, grey when no hub is paired.
- **Refresh:** when you add it, every 30 minutes (Android's shortest widget period), when you pair, re-pair or forget the hub, and when you tap the refresh button. Each read is one `GET /api/status` plus `GET /api/timers` with your saved token, and gives up after 8 s.
- **Tap anywhere else** to open the app. The widget only shows status: Wake PC, Power and timers stay in the app, so a power command still goes through the approval sheet.
- It uses the app's existing network access; no new permission.

## 7. Commands
| Command | Approval | What it does |
|---|---|---|
| `hub.status` | no | hub info |
| `node.list` | no | list nodes |
| `pc.wake` | no | WOL from the hub, plus `wake_pc` on the node |
| `pc.power_pulse` | **yes** | 300 ms PWR_SW pulse |

Full spec: [PROTOCOL.md](PROTOCOL.md) (v0.2).

### Standalone mode (no Pi needed) ⚠️ UNTESTED ON HARDWARE
The ESP32 serves HTTP on port 80 (mDNS `pyra-<node_id>.local`): `GET /health` (no auth), `POST /wake` (`Authorization: Bearer <wake_token>` or `<hub_token>`, max 1 per 10 s), `POST /pulse` (HMAC-signed body only). Since firmware 0.4, provision `wake_token=$NODE_WAKE_TOKEN` and give the phone that one: it can wake the PC but can't sign pulses. The Android app (0.5+) uses `/wake` as its Direct ESP32 fallback, with this wake_token. See PROTOCOL.md.

## 8. Safety
- `pc.power_pulse` needs a single-use approval token (30 s TTL) from the hub **and** the hold-to-confirm gesture on the phone. The hub then HMAC-signs the command; the node checks the signature, a ±30 s timestamp window and replayed ids, and refuses pulses if it has no NTP time (fail closed).
- The firmware hard-caps a pulse at 300 ms, so a larger value from the hub is ignored. It also enforces a cooldown, and GPIO26 stays LOW at boot.
- Every command is written to the audit log at `/var/lib/pyra-claw/audit.jsonl`.
- The auth token gates every API call. Keep the hub on a trusted network or the USB tether, and never expose port 8787 to the internet.

## 9. Troubleshooting
| Symptom | Check |
|---|---|
| App says 401 | Token is wrong. Compare it with `/etc/pyra-claw/config.toml` |
| Node shows offline | ESP32 Wi-Fi/MQTT settings (`mqtt_user`/`mqtt_pass` must match `node-credentials`). Run `sudo bash -c 'source /etc/pyra-claw/node-credentials; mosquitto_sub -u "$HUB_MQTT_USER" -P "$HUB_MQTT_PASS" -t "pyra/#" -v'` on the Pi. Check `sudo ufw status` |
| Pulse rejected (`power_pulse:rejected_*` in status) | `no_time_sync`: node can't reach NTP. Check `chronyc clients` and `sudo ufw status` (123/udp) on the Pi, and the `ntp` value in node status. `bad_sig`: `hub_token` differs between hub and node. `stale_ts`: Pi clock is off. See PROTOCOL.md |
| WOL doesn't wake the PC | BIOS WOL is off, Fast Startup is on, MAC is wrong, or the PC is on a different subnet |
| Pulse does nothing | PWR_SW polarity. Swap the PC817 pins 3 and 4 |
| Hub won't start | `journalctl -u pyra-hub -e`. The token must not be `CHANGE_ME` |

## 10. Help
- Open an issue in this repo.
- See `docs/PROTOCOL.md` and `docs/CASES.md`, and the Help tab in the app.

## 11. Timers and device power (v0.3) ⚠️ UNTESTED ON HARDWARE / PHONES
Nothing in this section has been tested on real hardware or phones. The hub logic has unit tests with a mock backend only.

Claim tags: **[Certain]** means verified from a cited source or the code. **[Likely]** means well supported but not verified on our hardware. **[Guessing]** means plausible but unverified.

### 11.1 How it works
- **The hub is the scheduler [Certain].** Timers are stored in `[hub] timers_file` and run on the Pi even when no phone is connected. The app only edits timers and shows their state.
- A timer is a schedule (once, daily, weekly or manual) plus a sequence of steps. Each step is `charge.on`, `charge.off`, `device.power_on`, `device.power_off` or `pc.wake`, with a delay before it. Sequences let you act on devices one by one, for example "charge.off phone1, wait 10 s, charge.off phone2".
- If the hub is down at fire time, that run is skipped, not replayed.
- **Approval:** `device.power_off` (and `pc.power_pulse`) are gated.
  - When you save a timer that contains gated steps, the app requests a one-time `timer.arm` approval. The hub writes a `timer_preapproved` audit entry listing the steps.
  - If you change those steps, the hub asks for approval again.
  - Gated steps on a timer that is not pre-approved are blocked at run time.
  - See [PROTOCOL.md](PROTOCOL.md#approval-in-timers-design-choice-pre-approval).

### 11.2 Configuring devices (hub `config.toml`)
```toml
[hub]
timers_file = "/var/lib/pyra-claw/timers.json"

[devices.phone1]
label = "Pixel on hub port 2"
charge = { backend = "uhubctl", location = "1-1", port = 2 }

[devices.phone2]
label = "Rooted Nexus 6 over adb"
charge = { backend = "adb", serial = "ZX1G22ABCD", profile = "nexus6" }
power_off = { backend = "adb", serial = "ZX1G22ABCD" }

[devices.phone3]
charge = { backend = "mock" }
```
`power_on` and `power_off` fall back to the `charge` backend when they are not set. `GET /api/devices` lists what the hub loaded.

### 11.3 Charge backends
| Backend | How it works | Hardware needed | Status |
|---|---|---|---|
| `uhubctl` | Runs `uhubctl -l <location> -p <port> -a on\|off`, which switches VBUS on a hub port. No VBUS means no charging. | A USB hub with real **per-port power switching** (PPPS), e.g. UUGear MEGA4, plus uhubctl ≥ 2.6.0 (Pi 5 support). Needs root or a udev rule. | implemented |
| `adb` | `adb -s <serial> shell su -c '<profile>'` writes the kernel charging control (sysfs/debugfs). | **Rooted** phone, USB debugging authorised, known control node for that kernel | implemented (profiles `nexus5`, `nexus6`, `generic`) |
| `esp32_relay` | Hub publishes `{"action":"usb_power","channel":N,"on":bool}` over MQTT to an ESP32 that drives a relay or high-side MOSFET on the USB 5 V line. `on:false` is HMAC-signed by the hub. | ESP32 (firmware ≥ 0.4, `usb_pins` provisioned) plus relay or logic-level P-MOSFET high-side switch per channel, see 4.1 | implemented in firmware 0.4 (untested on hardware) |
| `mock` | Records calls only | none | implemented (tests/demo) |

Evidence:
- **Pi 5 onboard ports are ganged [Certain].** All four USB ports share one power switch, so uhubctl can only turn them all on or off together. That would also cut power to anything else plugged in. Use an external PPPS hub. Sources: [uhubctl README](https://github.com/mvp/uhubctl#raspberry-pi-b2b3b4b5) and [uhubctl issue #547](https://github.com/mvp/uhubctl/issues/547).
- **Cutting VBUS stops charging [Certain].** USB charging current comes from VBUS. Many hubs advertise switching but don't actually cut VBUS; check yours against the uhubctl compatible list [Certain, per README].
- **adb profiles [Likely].**
  - The node paths come from Chromium's device-control code ([catapult `devil/android/battery_utils.py`](https://chromium.googlesource.com/catapult/+/HEAD/devil/devil/android/battery_utils.py)):
    - Nexus 5: bq24192 `INPUT_SRC_CONT` debugfs
    - Nexus 6: `/sys/class/power_supply/battery/charging_enabled`
  - Paths differ by kernel. On some devices `battery_charging_enabled` only *pauses* charging at a level ([android.stackexchange #200032](https://android.stackexchange.com/questions/200032)).
  - `generic` writes `/sys/class/power_supply/battery/battery_charging_enabled`, which some kernels treat as "pause at level" rather than a hard input cut [Guessing per device].
- **`dumpsys battery set …` does not stop charging [Certain].** It only fakes the reported state, so we don't use it.
- **adb `device.power_off` = `adb shell reboot -p` [Likely].** It asks for a normal shutdown on a debug-authorised phone. Some builds need root for it.
- **`device.power_on` via USB power restore [Guessing].**
  - uhubctl power_on cycles the port (off, then on), hoping the phone boots on charger insertion.
  - Many phones only show an off-mode charging animation instead of booting. Some bootloaders can be set to boot on charge, e.g. `fastboot oem off-mode-charge 0` on some Pixel/Nexus devices [Guessing].
  - adb cannot power on a phone that is off.

### 11.4 Phone app: Timers tab and background link
- The **Timers** tab is described in section 6.
- **Settings > Background link** starts a foreground service with a "Hub link" notification (with a Stop action). It shares the app's single `/ws` connection, keeps it open with the screen off, logs to Activity > This phone, and accepts droidcommand-AI commands. The switch is remembered and the service is restarted when the app opens.
  - It uses the FGS type `connectedDevice` (Android 14+ requires `FOREGROUND_SERVICE_CONNECTED_DEVICE` plus a prerequisite such as `CHANGE_NETWORK_STATE`). It falls back to `dataSync`, which Android 15 limits to 6 h per 24 h [Certain, Android docs: [FGS types](https://developer.android.com/develop/background-work/services/fgs/service-types)].
  - A partial wake lock is held only while a command is in flight (max 60 s).
  - Android 13+ asks for notification permission. For reliable screen-off use, exempt the app from battery optimization (Settings > Background link > Battery optimization > Allow) [Likely].
- **droidcommand-AI:** the app registers as an `EXTERNAL_NODE` (STUB; the contract is not final). droidcommand-AI sends broadcast `ai.droidcommand.action.REMOTE_COMMAND` with extra `envelope` (remote.command JSON).
  - The receiver is protected by the signature permission `com.victorious.pyraclaw.permission.EXTERNAL_NODE`, so the sender must be signed with the same key.
  - Commands are only accepted while the service is running; Android 12+ blocks starting it from the background.
  - Gated commands still need an `approval_token`.
