import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import victorserver as server


class DashboardTests(unittest.TestCase):
    def test_memory(self):
        mem = server.memory("MemAvailable: 2048 kB\nMemTotal: bad kB\nMemFree: 5 kB")
        self.assertEqual(mem, {"MemTotal": None, "MemAvailable": 2})

    def test_sensor(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            zone = root / "thermal_zone0"
            zone.mkdir()
            (zone / "type").write_text("gpu")
            (zone / "temp").write_text("50000")
            self.assertIsNone(server.cpu_temperature(root))
            (zone / "type").write_text("cpu-thermal")
            self.assertEqual(server.cpu_temperature(root), 50.0)

    @patch("victorserver.subprocess.run")
    def test_unit_states(self, run):
        for load, active, expected in [
            ("not-found", "inactive", "missing"),
            ("loaded", "failed", "failed"),
            ("loaded", "active", "active"),
        ]:
            run.return_value = subprocess.CompletedProcess(
                [], 0, f"LoadState={load}\nActiveState={active}"
            )
            self.assertEqual(server.service("pyra-hub"), expected)

    @patch("victorserver.subprocess.run")
    def test_no_systemd(self, run):
        for error in (FileNotFoundError(), subprocess.TimeoutExpired("systemctl", 2)):
            run.side_effect = error
            self.assertEqual(server.service("ssh"), "unknown")
