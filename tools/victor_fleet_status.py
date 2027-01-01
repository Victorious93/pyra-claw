"""Optional local VictorLinux status reader. By Victorious."""

import http.client
import json
import socket
from pathlib import Path

MAX_BYTES = 1024 * 1024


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
            "connected": row["connected"],
            "enabled": row["enabled"],
            "paused": row["paused"],
            "active_jobs": len(row["active_jobs"]),
        })
    return {"status": "available", "paired": workers}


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


def fleet_lines(data):
    if data["status"] != "available":
        return ["Coordinator unavailable"]
    rows = []
    for index, worker in enumerate(data["paired"], 1):
        flags = ["Connected" if worker["connected"] else "Disconnected"]
        if not worker["enabled"]:
            flags.append("disabled")
        if worker["paused"]:
            flags.append("paused")
        flags.append(f"active jobs: {worker['active_jobs']}")
        rows.append(f"Device {index} · " + " · ".join(flags))
    return rows or ["No paired devices"]
