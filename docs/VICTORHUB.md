# VictorHub on VictorLinux Server

VictorHub is the dock interface. VictorServer displays host and Fleet information.
Only the existing VictorLinux coordinator assigns work. This preview does not install
the standalone Bookworm hub, change network rules, pair a companion app or start any
background service. The standalone hub API keeps port 8787.

## Read the dashboard

From this checkout on Linux with Python 3.11 or later, as your regular user, run

```sh
python3 tools/victorhub.py status
python3 tools/victorhub.py status --json
python3 tools/victorhub.py web
```

The VictorLinux Server profile installs the same commands as `victorhub status` and
`victorhub web`. To read paired workers and job counts, run on the host that already
owns the coordinator. Set VICTOR_FLEET_DIR to its existing private directory, then run

```sh
python3 tools/victorhub.py web --fleet-dir "${VICTOR_FLEET_DIR:?set the existing coordinator directory}"
```

Open http://127.0.0.1:8788/ on that machine. The page is read-only and visible to other
local users. With SSH already enabled and trusted, a phone can forward the same port
using `ssh -N -L 127.0.0.1:8788:127.0.0.1:8788 username@pi-host`. Refresh after five
seconds for a new snapshot. Stop with Ctrl+C. Use `--port` if 8788 is busy and adjust
the tunnel and browser address to match. Do not expose the port to the network.

The dashboard reads only GET /status over admin.sock. It excludes names, keys, device
IDs, prompts, operation lists and job details. Phone and Linux labels are inferred from
reported capabilities. A row number is temporary. It cannot identify a charging port.
Connected devices may report last-known battery, charging and thermal stress. Missing
data is unavailable. Disconnected devices lose these readings on refresh. A connected
worker may still lack model readiness or permissions.

## Optional local PC wake

Use only on your trusted LAN after verifying Wake-on-LAN on your own PC. As the local
owner, create ~/.config/victorhub with permissions 0700 and an owner-only file named
wake.mac (0600) containing just the PC Ethernet MAC. One way to set up a new target
without replacing an existing file is

```sh
(
  set -euC
  umask 077
  mkdir -p "$HOME/.config/victorhub"
  printf 'PC Ethernet MAC (six pairs separated by colons) > '
  IFS= read -r target
  printf '%s\n' "$target" > "$HOME/.config/victorhub/wake.mac"
)
```

After confirming the target, `python3 tools/victorhub.py wake --confirm wake-pc`
(installed command `victorhub wake --confirm wake-pc`) attempts one UDP broadcast
on port 9. Each attempt reserves a 30-second cooldown, including failures. A receipt
reports only local packet submission. Confirm the worker separately before dispatch.
There is no automatic retry, internet relay, ESP32 pulse or power-off fallback. The
web page cannot wake the PC. Move wake.mac out of this directory to disable wake.

No real PC wake, phone dock or Pi boot has been verified.
