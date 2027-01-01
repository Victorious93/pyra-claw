import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from socketserver import UnixStreamServer
from unittest.mock import patch

import victorserver
from victor_fleet_status import MAX_BYTES, fleet_lines, read_fleet, summarize
from victorserver_web import render

PAIRED = dict(state="paired", name="private-name", id="private-id", connected=True,
              enabled=False, paused=True, active_jobs=["private-job"])
SAMPLE = dict(running=True, data_dir="private-dir", devices=[PAIRED, {"state": "revoked"}])


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.requests.append(self.path)
        body = self.server.body
        self.send_response(self.server.code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class FleetTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        server = UnixStreamServer(str(Path(self.folder) / "admin.sock"), Handler)
        self.server = server
        self.addCleanup(server.server_close)
        server.requests = []
        server.code = 200
        server.body = json.dumps(SAMPLE).encode()
        thread = threading.Thread(target=server.serve_forever, args=(0.01,))
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)

    @patch("victorserver.service", return_value="active")
    def test_opt_in_and_redaction(self, _):
        self.assertNotIn("fleet", victorserver.snapshot())
        self.assertEqual(self.server.requests, [])
        snap = victorserver.snapshot(self.folder)
        self.assertEqual(self.server.requests, ["/status"])
        self.assertEqual(snap["fleet"]["paired"], [
            dict(connected=True, enabled=False, paused=True, active_jobs=1)
        ])
        for output in (json.dumps(snap), victorserver.dashboard(snap), render(snap).decode()):
            self.assertNotIn("private-", output)
        self.assertIn("disabled · paused · active jobs: 1", victorserver.dashboard(snap))

    def test_unavailable(self):
        for raw in (b"{}", b"broken", b"x" * (MAX_BYTES + 1),
                    b'{"running":true,"devices":[{"state":"paired","connected":"false"}]}'):
            self.server.body = raw
            self.assertEqual(read_fleet(self.folder), {"status": "unavailable"})
        self.assertEqual(read_fleet(self.folder + "/missing"), {"status": "unavailable"})

    def test_no_redirect(self):
        self.server.code = 302
        self.assertEqual(read_fleet(self.folder), {"status": "unavailable"})
        self.assertEqual(self.server.requests, ["/status"])

    def test_empty_and_disconnected(self):
        self.assertEqual(fleet_lines(summarize(dict(running=True, devices=[]))),
                         ["No paired devices"])
        result = summarize(dict(running=True, devices=[dict(PAIRED, connected=False)]))
        self.assertIn("Disconnected", fleet_lines(result)[0])
