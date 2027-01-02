<div align="center">

<img src="assets/logo.png" width="200" alt="VictorHub logo"/>

# VictorHub

**Raspberry Pi 5 + ESP32 command hub for the Victorious fleet.**

Formerly Pyra Claw. The app, widget and dashboard now use VictorHub. The repository,
Android application ID, pairing, service names, hardware filenames and node IDs stay
compatible. Earlier screenshots and discovery results may show the former name.

<p>
  <a href="https://github.com/Victorious93/pyra-claw/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/Victorious93/pyra-claw/ci.yml?branch=main&style=flat-square&labelColor=0B0F1A&logo=githubactions&logoColor=00E5FF&label=CI" alt="CI"/></a>
  <a href="https://github.com/Victorious93/pyra-claw/releases"><img src="https://img.shields.io/github/v/release/Victorious93/pyra-claw?include_prereleases&style=flat-square&labelColor=0B0F1A&color=00E5FF&label=release" alt="Release"/></a>
  <img src="https://img.shields.io/badge/license-MIT-FF2BD6?style=flat-square&labelColor=0B0F1A" alt="License"/>
  <img src="https://img.shields.io/badge/platform-Pi%205%20%26%20ESP32%20%26%20Android-00E5FF?style=flat-square&labelColor=0B0F1A" alt="Platform"/>
  <a href="https://victorious-framework.pages.dev"><img src="https://img.shields.io/badge/Victorious-Framework-FF2BD6?style=flat-square&labelColor=0B0F1A" alt="Victorious Framework"/></a>
</p>

<p><a href="https://github.com/Victorious93/pyra-claw/releases">Releases</a> · <a href="https://victorious-framework.pages.dev">Victorious Framework</a></p>

</div>

---

A Raspberry Pi 5 + ESP32 command hub for the Victorious fleet. You control it from an Android phone over USB-C tethering or Wi-Fi. The hub relays signed commands over MQTT to ESP32 nodes. The first node wakes the owner's PC with **Wake-on-LAN** and an approval-gated, opto-isolated **PWR_SW pulse** (300 ms or less). The Android app works on its own and also registers as a droidcommand-AI `EXTERNAL_NODE`. Package id: `com.victorious.pyraclaw` (the Android companion; the hub and hardware are not Android packages).

> ⚠️ **Concept / untested on real hardware.** Hub, firmware and app features are written and tested in software only (unit tests, mock servers, Robolectric renders). Nothing here has been run against a real Pi, ESP32 or phone yet.

## Features

| Part | What is in the code |
|---|---|
| **Hub** (`hub/`, Python / FastAPI, Pi OS Bookworm) | HTTP API with auth, command queue, device registry, signed messages, MQTT bridge, Wake-on-LAN, power control, and a timer scheduler (device charge/power backends) |
| **Firmware** (`firmware/esp32-wake/`, PlatformIO) | Wake node with an HMAC-gated PWR_SW pulse, NTP (hub chrony first, then `pool.ntp.org`), and `usb_power` channels (protocol v0.4, safe-pin allowlist) |
| **Android app** (`android/`, Kotlin + Compose, v0.5.0) | Pairing, live dashboard, approval countdown, devices, timers editor and tab, activity log, help, a **home-screen widget dashboard** (hub, nodes online, running or next timer), and **Direct ESP32 mode** (Wake PC falls back to the node's `POST /wake` when the hub is unreachable) |
| **Hardware** (`hardware/case/`) | Parametric OpenSCAD enclosure for the Pi 5, ESP32, PC817 opto-isolator and Coral, plus a Nexus phone rack variant |
| **Installer** | `hub/install.sh` (including a chrony NTP server for LAN/USB subnets; skip with `--no-ntp`) and `tools/provision.py` |

Direct mode never holds the hub token: the Power button stays hub-only, and hub refusals never fall back to the node.

## Visuals

<p align="center">
  <img src="assets/visuals/02_hero_desk_setup_16x9_alt-zimage.png" width="640" alt="VictorHub desk setup"/>
</p>

Earlier renders of the Compose screens with sample data (via Robolectric, not run against real hardware):

<p align="center">
  <img src="docs/img/app/02-dashboard.png" width="170" alt="Dashboard"/>
  <img src="docs/img/app/04-approval-countdown.png" width="170" alt="Approval countdown"/>
  <img src="docs/img/app/06-timers.png" width="170" alt="Timers"/>
  <img src="docs/img/app/07-timer-editor.png" width="170" alt="Timer editor"/>
</p>
<p align="center">
  <img src="docs/img/app/01-onboarding.png" width="170" alt="Pairing"/>
  <img src="docs/img/app/05-devices.png" width="170" alt="Devices"/>
  <img src="docs/img/app/08-activity.png" width="170" alt="Activity"/>
  <img src="docs/img/app/10-help.png" width="170" alt="Help"/>
</p>
<p align="center"><img src="assets/visuals/05a_architecture.png" width="640" alt="Architecture"/></p>

## VictorHub on VictorLinux Server

On Android, tap **VictorServer · View fleet** on the pairing screen or dashboard.
Follow the SSH tunnel instructions and tap **Open dashboard**. This opens only
the loopback viewer in your browser. It never sends a pairing token or starts
a tunnel for you. The full hardware API remains separate.

[VictorHub setup](docs/VICTORHUB.md) brings the VictorServer dashboard and a separate, owner-confirmed Wake-on-LAN command to Linux. Try `python3 tools/victorhub.py web` on loopback port 8788. The optional local Fleet view shows phone and Linux worker status, reported battery and thermal stress, and job counts. The VictorLinux coordinator alone assigns jobs. Standalone setup and the Android pairing API on 8787 stay independent.

## VictorServer local dashboard

From the checkout on Linux with Python 3.11+, run `python3 tools/victorserver.py` or add `--json`. No hub installation, root access or network listener is needed. For live updates run `watch -n 10 python3 tools/victorserver.py`.

The snapshot shows available RAM, root filesystem space, CPU temperature when supported and optional systemd services. Missing means the unit name was not found. Unknown means the measurement was unavailable. Active only describes the local process state. It does not confirm pairing or connectivity.

Run tests with `python3 -m unittest discover -s tools -p 'test_victorserver*.py'`. Physical Pi testing is pending.

### Optional VictorLinux device status

Use this only on the host already running the [VictorLinux coordinator](https://github.com/Victorious93/VictorLinux/tree/main/fleet), as its owner.
Set VICTOR_FLEET_DIR to the existing private directory containing admin.sock. Leave socket permissions unchanged.
If your coordinator is on the PC, run these commands there. Do not copy its state to a Pi.

```sh
python3 tools/victorserver.py --fleet-dir "${VICTOR_FLEET_DIR:?Set the coordinator directory first}"
python3 tools/victorserver.py --json --fleet-dir "${VICTOR_FLEET_DIR:?Set the coordinator directory first}"
python3 tools/victorserver_web.py --fleet-dir "${VICTOR_FLEET_DIR:?Set the coordinator directory first}"
```

Omitting the flag skips the coordinator entirely. The viewer makes only GET /status over the local Unix socket.
Each paired device has a temporary number, connection state, enabled and pause flags, and an active job count.
Numbers can change between snapshots. Connected does not establish readiness. Only fixed device categories and selected readings are shown. Names, identifiers, raw capabilities and job details stay out of the views.
Local users of the web page can see this summary. Unavailable means the request failed or the response was invalid or exceeded 1 MiB.
This feature does not enroll devices, move the coordinator or send commands.

### Optional phone view

On a Pi without the full hub running, start `python3 tools/victorserver_web.py` from the checkout. When using the hub API, use the [VictorHub viewer on 8788](docs/VICTORHUB.md) instead. Stop with Ctrl+C.
The read-only page binds to 127.0.0.1 on port 8787. Local users can read it without a password.
Keep the viewer on a trusted host. No pairing, power controls or hub credentials are involved.

With SSH access already set up, run this in your phone's terminal, replacing the login and host:

```sh
ssh -N -L 127.0.0.1:8787:127.0.0.1:8787 username@pi-host
```

Keep the tunnel open and visit http://127.0.0.1:8787/ on that phone. Use the numeric address and the same port.
Tap Refresh for a new snapshot. Readings are cached for five seconds and timestamps are UTC.

## Phone screen over USB (Dock mode) ⚠️ UNTESTED ON HARDWARE

`pyra-phone` lets the Pi read and tap a docked phone that runs DroidCommand AI (Android 9+) with **Dock mode** on.
The phone can keep its panel dark and stay awake.

1. On the phone, turn on Dock mode and copy the dock key.
2. On the Pi, save it to a file with `chmod 600`, and allow the Pi in the phone's USB debugging prompt.
3. Run `pyra-phone phone1 --serial SERIAL --key-file ~/phone1.dock-key read`, or add
   `screen = { serial = "...", key_file = "..." }` to `[devices.phone1]` and run `pyra-phone phone1 read`.
4. For an agent on the Pi, register `pyra-phone phone1 mcp` as a stdio MCP server.

Passwords, sign-in codes, payments and buttons such as Send or Publish come back as the owner's step. The phone
enforces this. `pyra-phone` is installed with the hub package (`/opt/pyra-claw/venv/bin/pyra-phone` after
`install.sh`) and opens nothing on the network; the hub's web API does not expose it. Fleet Guide: phone steps are in
droidcommand-AI `docs/DOCK_MODE.md`.

## Install

A debug APK for the Android app is on the [Releases page](https://github.com/Victorious93/pyra-claw/releases) (latest: `v0.1.0-debug`, older than the 0.5.0 source). CI also builds debug APKs. [Hardware images](images/README.md) covers the Pi 5 setup image and classic ESP32 merged firmware, verification and provisioning. Source installs remain available below. minSdk 26.

## Quick start

```bash
sudo ./hub/install.sh                       # on the Pi
cd firmware/esp32-wake && pio run -t upload # ESP32 (after creating include/config.h)
cd android && ./gradlew assembleDebug       # APK
```

Details: [Manual](docs/MANUAL.md) · [Build guide](docs/BUILD_GUIDE.md) · [Provisioning](docs/PROVISIONING.md) · [Scenarios](docs/SCENARIOS.md) · [Protocol](docs/PROTOCOL.md) · [Case print specs](docs/CASES.md).

## Permissions (Android)

`INTERNET`, `ACCESS_NETWORK_STATE`, `CHANGE_NETWORK_STATE`, `CHANGE_WIFI_MULTICAST_STATE`, `FOREGROUND_SERVICE` (connected device and data sync), `POST_NOTIFICATIONS`, `WAKE_LOCK` and `REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`. No root.

## Safety

The PWR_SW pulse goes through an opto-isolator, is limited to 300 ms and needs approval. Mains and PC wiring are your responsibility: read the wiring section of the [manual](docs/MANUAL.md) first, which is marked concept/untested.

---

## Victorious fleet

VictorHub is part of the [Victorious Framework](https://victorious-framework.pages.dev), a family of Android and PC tools by Victorious. **Every app works standalone; fleet integrations are optional** and never required.

Related: [droidcommand-AI](https://github.com/Victorious93/droidcommand-AI) (fleet controller), [victorious-fleet](https://github.com/Victorious93/victorious-fleet) (index of all fleet apps), [fleet-manifest](https://github.com/Victorious93/fleet-manifest) (fleet status feed). The full roster lives in [victorious-fleet](https://github.com/Victorious93/victorious-fleet), and live status is in [fleet-manifest](https://github.com/Victorious93/fleet-manifest).

## Contributing

Issues and pull requests are welcome. Keep changes focused, match the existing code style, never commit secrets or release keys, and keep any fleet integration optional so the app still works on its own. Open a PR against the default branch and wait for CI to pass.

## License

MIT License, Copyright (c) 2026 Victorious. See [LICENSE](LICENSE).

## Security checks

`.github/workflows/security-scan.yml` scans for committed secrets (gitleaks, full git history) and known-vulnerable dependencies (osv-scanner, plus direct Gradle dependencies) on every pull request, on pushes to `main` and weekly. It is report-only: findings show as warnings and in the run summary, with secret values redacted, and never block a merge.


## Integration plans

[Computers, Phone Rack and hardware controls](ROADMAP.md) track optional VictorLinux and VictorKVM work and physical acceptance.
