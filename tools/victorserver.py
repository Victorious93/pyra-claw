"""Local, read-only VictorServer dashboard for Linux. By Victorious."""

import argparse
import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from victor_fleet_status import fleet_lines, read_fleet

UNITS = ("pyra-hub", "mosquitto", "tailscaled", "headscale", "ssh")


def read(path):
    try:
        return Path(path).read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return ""


def memory(text):
    result = {"MemTotal": None, "MemAvailable": None}
    for line in text.splitlines():
        fields = line.split()
        if len(fields) != 3 or fields[2] != "kB":
            continue
        key = fields[0].removesuffix(":")
        if key in result and fields[1].isdecimal():
            result[key] = int(fields[1]) // 1024
    return result


def cpu_temperature(root):
    for zone in sorted(root.glob("thermal_zone*")):
        if read(zone / "type") in {"cpu-thermal", "x86_pkg_temp", "cpu_thermal"}:
            try:
                return round(int(read(zone / "temp")) / 1000, 1)
            except ValueError:
                continue
    return None


def service(unit):
    try:
        proc = subprocess.run(
            ["systemctl", "show", "--no-pager", "-p", "LoadState", "-p", "ActiveState",
             unit + ".service"],
            capture_output=True, text=True, timeout=2,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    props = dict(line.split("=", 1) for line in proc.stdout.splitlines() if "=" in line)
    if props.get("LoadState") == "not-found":
        return "missing"
    if proc.returncode:
        return "unknown"
    return props.get("ActiveState") or "unknown"


def snapshot(fleet_dir=None):
    mem = memory(read("/proc/meminfo"))
    disk = shutil.disk_usage("/")
    data = {
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "ram_available_mib": mem["MemAvailable"],
        "ram_total_mib": mem["MemTotal"],
        "root_free_gib": round(disk.free / 2**30, 2),
        "cpu_celsius": cpu_temperature(Path("/sys/class/thermal")),
        "services": {unit: service(unit) for unit in UNITS},
    }
    if fleet_dir:
        data["fleet"] = read_fleet(fleet_dir)
    return data


def dashboard(data):
    def value(key, unit=""):
        return "unknown" if data[key] is None else f"{data[key]}{unit}"

    lines = [
        f"VictorServer   {data['timestamp']}",
        f"RAM available  {value('ram_available_mib')} / {value('ram_total_mib')} MiB",
        f"Root free      {value('root_free_gib', ' GiB')}",
        f"CPU            {value('cpu_celsius', ' °C')}",
        "",
        "Local services",
    ]
    lines.extend(f"{name:14} {state}" for name, state in data["services"].items())
    if "fleet" in data:
        lines.extend(["", "VictorLinux", *fleet_lines(data["fleet"])])
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit a single JSON snapshot")
    parser.add_argument("--fleet-dir", help="local VictorLinux directory containing admin.sock")
    args = parser.parse_args()
    data = snapshot(args.fleet_dir)
    print(json.dumps(data) if args.json else dashboard(data))
