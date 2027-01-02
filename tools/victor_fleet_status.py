"""Optional local VictorLinux status reader. By Victorious."""

import http.client
import json
import socket
from pathlib import Path

MAX_BYTES = 1024 * 1024


JOB_STATES = ("queued", "assigned", "running", "awaiting_approval", "needs_review")
THERMAL = ("none", "light", "moderate", "severe", "critical", "emergency", "shutdown")


def _details(row):
    # Classify the paired record, never a USB port. Expose only fixed labels.
    caps = row.get("capabilities", {})
    state = row.get("device_state", {})
    if not isinstance(caps, dict) or not isinstance(state, dict):
        raise ValueError
    ops = caps.get("operations", {})
    if not isinstance(ops, dict):
        raise ValueError
    details = {}
    if caps.get("platform") == "linux" or any(key.startswith("linux.") for key in ops):
        details["kind"] = "Linux"
    elif caps.get("platform") in ("android", "droidcommand") or ops:
        details["kind"] = "Phone"
    if row["connected"]:
        battery = state.get("battery_percent")
        if type(battery) is int and 0 <= battery <= 100:
            details["battery_percent"] = battery
        if type(state.get("charging")) is bool:
            details["charging"] = state["charging"]
        if state.get("thermal") in THERMAL:
            details["thermal"] = state["thermal"]
    return details


class LocalCoordinator(http.client.HTTPConnection):
    def __init__(self, directory):
        super().__init__("localhost", timeout=2)
        self.path = str(Path(directory) / "admin.sock")

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)


def summarize(data):
    if not isinstance(data, dict) or data.get("running") is not True:
        raise ValueError
    if not isinstance(data.get("devices"), list):
        raise ValueError
    workers = []
    for row in data["devices"]:
        if not isinstance(row, dict) or not isinstance(row.get("state"), str):
            raise ValueError
        if row["state"] != "paired":
            continue
        if not all(isinstance(row.get(k), bool) for k in ("connected", "enabled", "paused")):
            raise ValueError
        if not isinstance(row.get("active_jobs"), list):
            raise ValueError
        workers.append({
            **_details(row),
            "connected": row["connected"],
            "enabled": row["enabled"],
            "paused": row["paused"],
            "active_jobs": len(row["active_jobs"]),
        })
    result = {"status": "available", "paired": workers}
    if "job_counts" in data:
        counts = data["job_counts"]
        if not isinstance(counts, dict):
            raise ValueError
        jobs = {key: counts.get(key, 0) for key in JOB_STATES}
        if any(type(n) is not int or not 0 <= n <= 2**63 - 1 for n in jobs.values()):
            raise ValueError
        result["jobs"] = jobs
    return result


def read_fleet(directory):
    conn = LocalCoordinator(directory)
    try:
        conn.request("GET", "/status")
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError
        raw = response.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError
        return summarize(json.loads(raw))
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        return {"status": "unavailable"}
    finally:
        conn.close()


def worker_flags(worker):
    flags = []
    if not worker["enabled"]:
        flags.append("disabled")
    if worker["paused"]:
        flags.append("paused")
    flags.append(f"active jobs: {worker['active_jobs']}")
    if "battery_percent" in worker:
        flags.append(f"{worker['battery_percent']}% battery")
    if "charging" in worker:
        flags.append("charging" if worker["charging"] else "not charging")
    if "thermal" in worker:
        flags.append("thermal stress: " + worker["thermal"])
    return flags


def fleet_lines(data):
    if data["status"] != "available":
        return ["Coordinator unavailable"]
    rows = []
    if "jobs" in data:
        rows.append(" · ".join(f"{key.replace('_', ' ')}: {n}" for key, n in data["jobs"].items()))
    for index, worker in enumerate(data["paired"], 1):
        state = "Connected" if worker["connected"] else "Disconnected"
        rows.append(f"{worker.get('kind', 'Device')} {index} · {state} · " +
                    " · ".join(worker_flags(worker)))
    if not data["paired"]:
        rows.append("No paired devices")
    return rows
