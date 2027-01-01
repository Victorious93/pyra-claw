import threading
import unittest
from http.client import HTTPConnection
from unittest.mock import patch

from victorserver_web import Dashboard


class WebTests(unittest.TestCase):
    def setUp(self):
        self.server = Dashboard(0)
        self.addCleanup(self.server.server_close)
        thread = threading.Thread(target=self.server.serve_forever, args=(0.02,))
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.shutdown)

    def request(self, path="/", method="GET", headers=None):
        conn = HTTPConnection(*self.server.server_address, timeout=3)
        try:
            conn.request(method, path, headers=headers or {})
            response = conn.getresponse()
            return response.status, response.headers, response.read().decode()
        finally:
            conn.close()

    @patch("victorserver_web.snapshot")
    def test_view(self, sample):
        sample.return_value = dict(timestamp="now", ram_total_mib=4096,
                                   ram_available_mib=0, root_free_gib=10,
                                   cpu_celsius=None, services={"ssh": "<active>"})
        status, headers, body = self.request()
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        self.assertIn("Unavailable", body)
        self.assertIn("&lt;active&gt;", body)
        self.assertIn("0 <small>MiB", body)
        self.request()
        sample.assert_called_once()
        self.server.expires = 0
        sample.side_effect = OSError("private")
        status, _, body = self.request()
        self.assertEqual(status, 503)
        self.assertNotIn("private", body)

    @patch("victorserver_web.snapshot")
    def test_boundaries(self, sample):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertEqual(self.request(headers={"Host": "outside.invalid"})[0], 403)
        self.assertEqual(self.request("/config.toml")[0], 404)
        self.assertEqual(self.request(method="POST")[0], 501)
        sample.assert_not_called()
