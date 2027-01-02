"""Optional loopback-only viewer for VictorServer. By Victorious."""

import argparse
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from string import Template
from time import monotonic

from victor_fleet_status import worker_flags
from victorserver import snapshot

PAGE = Template(Path(__file__).with_name("victorserver.html").read_text(encoding="utf-8"))


def render_fleet(data):
    if data["status"] != "available":
        return '<h2>VictorLinux</h2><p class="warning">Coordinator unavailable</p>'
    jobs = data.get("jobs", {})
    queue = "".join(
        f'<div><b>{value}</b>{escape(key.replace("_", " ").capitalize())}</div>'
        for key, value in jobs.items()
    )
    content = [f'<h2>Job queue</h2><div class="queue">{queue}</div>'] if queue else []
    workers = data["paired"]
    online = sum(w["connected"] for w in workers)
    content.append(f'<h2>Paired devices <small>{online} of {len(workers)} connected</small></h2>')
    cards = []
    for index, worker in enumerate(workers, 1):
        status = "Connected" if worker["connected"] else "Disconnected"
        kind = escape(worker.get("kind", "Device"))
        style = "ok" if worker["connected"] else "muted"
        flags = worker_flags(worker)
        if kind == "Phone" and "battery_percent" not in worker:
            flags.append("battery unavailable")
        if kind == "Phone" and "thermal" not in worker:
            flags.append("thermal status unavailable")
        if worker.get("thermal") in ("severe", "critical", "emergency", "shutdown"):
            style = "warning"
        cards.append(
            f'<li><div><b>{kind} {index:02d}</b><span class="{style}">{status}</span></div>'
            f'<p>{escape(" · ".join(flags))}</p></li>'
        )
    if cards:
        content.append('<ul>' + "".join(cards) + '</ul>')
        content.append("<p>Numbers follow the current list, not the dock slots. "
                       "Readings are last reported. A connection alone does not confirm readiness.</p>")
    else:
        content.append("<p>No paired devices</p>")
    return "".join(content)


def render(data):
    def metric(key, unit):
        value = data[key]
        return "Unavailable" if value is None else escape(str(value)) + f" <small>{unit}</small>"

    rows = []
    for name, state in data["services"].items():
        style = {"active": "ok", "failed": "error"}.get(state, "")
        rows.append(f'<dt>{escape(name)}</dt><dd class="{style}">{escape(state)}</dd>')
    fleet = render_fleet(data["fleet"]) if "fleet" in data else ""
    return PAGE.substitute(
        fleet=fleet,
        timestamp=escape(data["timestamp"]),
        ram=metric("ram_available_mib", "MiB"),
        total=metric("ram_total_mib", "MiB"),
        disk=metric("root_free_gib", "GiB"),
        cpu=metric("cpu_celsius", "°C"),
        services="".join(rows),
    ).encode("utf-8")


class Viewer(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(5)
        super().setup()

    def do_GET(self):
        port = self.server.server_port
        if self.headers.get_all("Host") != [f"127.0.0.1:{port}"]:
            self.send_error(403)
            return
        if self.path != "/":
            self.send_error(404)
            return
        try:
            body = self.server.page()
        except OSError:
            self.send_error(503, "Host data unavailable")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'unsafe-inline'; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)


class Dashboard(HTTPServer):
    def __init__(self, port=8787, fleet_dir=None):
        super().__init__(("127.0.0.1", port), Viewer)
        self.fleet_dir = fleet_dir
        self.cached = None
        self.expires = 0

    def page(self):
        if self.cached is None or monotonic() >= self.expires:
            self.cached = render(snapshot(self.fleet_dir))
            self.expires = monotonic() + 5
        return self.cached


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fleet-dir", help="local VictorLinux directory containing admin.sock")
    with Dashboard(fleet_dir=parser.parse_args().fleet_dir) as server:
        print(f"VictorServer at http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
