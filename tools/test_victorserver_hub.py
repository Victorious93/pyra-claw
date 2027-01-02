"""VictorHub integration boundaries. No network packets are sent."""

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

import victorhub
from victor_fleet_status import summarize
from victorserver_web import render_fleet

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hub/src"))
import local_wake


class HubTests(unittest.TestCase):
    def test_phone_rack_with_linux_and_private_job(self):
        phone = dict(state="paired", connected=True, enabled=True, paused=False,
                     capabilities={"platform": "android"}, active_jobs=["secret"],
                     device_state={"battery_percent": 0, "charging": True, "thermal": "severe"})
        linux = dict(phone, capabilities={"operations": {"linux.hash": {}}}, device_state={})
        devices = [phone] * 3 + [dict(phone, connected=False), linux, dict(phone, state="revoked")]
        data = summarize(dict(running=True, devices=devices, job_counts={"queued": 2, "secret": 4}))
        self.assertEqual(len(data["paired"]), 5)
        self.assertNotIn("battery_percent", data["paired"][3])
        self.assertNotIn("secret", json.dumps(data))
        html = render_fleet(data)
        for value in ("0% battery", "severe", "Phone 04", "Linux 05", "Disconnected", "2</b>Queued"):
            self.assertIn(value, html)
        self.assertNotIn("secret", html)

    def test_invalid_queue_and_metrics(self):
        for count in (True, -1, 2.5, "private"):
            with self.assertRaises(ValueError):
                summarize(dict(running=True, devices=[], job_counts={"running": count}))
        row = dict(state="paired", connected=True, enabled=True, paused=False, active_jobs=[],
                   device_state={"battery_percent": True, "charging": 1, "thermal": "<script>"})
        data = summarize(dict(running=True, devices=[row]))
        self.assertNotIn("thermal", data["paired"][0])
        self.assertNotIn("battery_percent", data["paired"][0])

    def test_no_implicit_wake_or_api_port(self):
        for args in ([], ["wake"], ["wake", "--conf", "wake-pc"], ["web", "--port", "8787"]):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                victorhub.main(args)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.target = self.folder / "wake.mac"
        self.target.write_text("02:00:00:00:00:01\n")
        self.target.chmod(0o600)

    @patch("local_wake.send_wol", return_value=102)
    def test_wake_once(self, send):
        if not os.geteuid():
            self.skipTest("requires non-root owner")
        result = local_wake.request_wake(self.folder)
        self.assertEqual(result["worker_readiness"], "unknown")
        self.assertNotIn("02:00", json.dumps(result))
        with self.assertRaises(ValueError):
            local_wake.request_wake(self.folder)
        send.assert_called_once_with("02:00:00:00:00:01")

    @patch("local_wake.send_wol", side_effect=OSError("offline"))
    def test_no_retry_after_error(self, send):
        if not os.geteuid():
            self.skipTest("requires non-root owner")
        with self.assertRaises(OSError):
            local_wake.request_wake(self.folder)
        with self.assertRaises(ValueError):
            local_wake.request_wake(self.folder)
        send.assert_called_once()

    @patch("local_wake.send_wol")
    def test_rejects_unsafe_or_missing_target(self, send):
        for value in ("", "00:00:00:00:00:00", "01:00:00:00:00:01", "02:00:00:00:00:01\nextra"):
            self.target.write_text(value)
            with self.assertRaises(ValueError):
                local_wake.request_wake(self.folder)
        self.target.write_text("02:00:00:00:00:01")
        self.target.chmod(0o644)
        with self.assertRaises(ValueError):
            local_wake.request_wake(self.folder)
        self.target.unlink()
        self.target.symlink_to(self.folder / "absent")
        with self.assertRaises((OSError, ValueError)):
            local_wake.request_wake(self.folder)
        send.assert_not_called()
