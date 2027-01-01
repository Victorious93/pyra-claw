import io
import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from pyra_hub import phone_screen
from pyra_hub.config import load_config
from pyra_hub.phone_screen import PhoneLink, PhoneScreenError, bridge_stdio, main

KEY = "ab" * 32


class FakePhone(BaseHTTPRequestHandler):
    """Behaves like the phone endpoint: dock key, and a Host header naming the phone's own port."""

    seen: list[dict] = []

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if self.headers["Host"] != "127.0.0.1:47821":
            return self._send(403, b"")
        if self.headers["Authorization"] != f"Bearer {KEY}":
            return self._send(401, b"")
        msg = json.loads(body)
        FakePhone.seen.append(msg)
        if "id" not in msg:
            return self._send(202, b"")
        refused = msg["params"]["name"] == "phone_act"
        result = {"content": [{"type": "text", "text": "screen"}], "isError": refused}
        self._send(200, json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}).encode())

    def _send(self, status, body):
        self.send_response(status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture
def phone():
    FakePhone.seen = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakePhone)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_address[1]
    server.shutdown()
    server.server_close()


class Adb:
    def __init__(self, port):
        self.port, self.calls = port, []

    def __call__(self, argv, timeout):
        self.calls.append(list(argv))
        out = "" if "--remove" in argv else f"{self.port}\n"
        return subprocess.CompletedProcess(argv, 0, out, "")


def test_forwards_once_and_sends_the_phone_port_as_host(phone):
    adb = Adb(phone)
    link = PhoneLink("SER1", KEY, runner=adb)
    assert link.call("phone_read_screen", {}) == (False, "screen")
    assert link.call("phone_act", {"action": "home", "reason": "t"})[0] is True
    link.close()
    assert adb.calls == [
        ["adb", "-s", "SER1", "forward", "tcp:0", "tcp:47821"],
        ["adb", "-s", "SER1", "forward", "--remove", f"tcp:{phone}"],
    ]


def test_a_wrong_key_says_so(phone):
    with pytest.raises(PhoneScreenError, match="dock key"):
        PhoneLink("SER1", "cd" * 32, runner=Adb(phone)).call("phone_read_screen", {})


def test_a_lost_request_is_not_sent_twice():
    posts = []

    def post(url, headers, body):
        posts.append(body)
        raise ConnectionResetError("gone")

    link = PhoneLink("SER1", KEY, runner=Adb(1), post=post)
    with pytest.raises(PhoneScreenError, match="did not answer"):
        link.call("phone_act", {"action": "tap", "element": 1, "reason": "t"})
    assert len(posts) == 1


def test_stdio_bridge_answers_requests_and_stays_quiet_for_notifications(phone):
    link = PhoneLink("SER1", KEY, runner=Adb(phone))
    out = io.StringIO()
    lines = [
        '{"jsonrpc":"2.0","method":"notifications/initialized"}\n',
        '{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"phone_read_screen"}}\n',
        "\n",
    ]
    bridge_stdio(link, lines, out)
    replies = [json.loads(x) for x in out.getvalue().splitlines()]
    assert [r["id"] for r in replies] == [7]


def test_stdio_bridge_reports_a_missing_phone_as_a_json_rpc_error():
    def runner(argv, timeout):
        return subprocess.CompletedProcess(argv, 1, "", "device not found")

    out = io.StringIO()
    bridge_stdio(PhoneLink("SER1", KEY, runner=runner), ['{"id":3,"method":"ping"}'], out)
    reply = json.loads(out.getvalue())
    assert reply["id"] == 3 and "device not found" in reply["error"]["message"]


def test_config_and_command_line(tmp_path, phone, monkeypatch, capsys):
    key_file = tmp_path / "phone1.key"
    key_file.write_text(KEY + "\n")
    config = tmp_path / "config.toml"
    config.write_text(
        f'[devices.phone1]\nscreen = {{ serial = "SER1", key_file = "{key_file}" }}\n'
    )
    assert load_config(config).devices["phone1"].screen["serial"] == "SER1"
    adb = Adb(phone)
    real = phone_screen.link_for
    monkeypatch.setattr(phone_screen, "link_for", lambda args: real(args, runner=adb))
    assert main(["phone1", "--config", str(config), "read"]) == 0
    assert capsys.readouterr().out == "screen\n"
    assert main(["phone1", "--config", str(config), "tap", "4"]) == 1
    assert FakePhone.seen[-1]["params"]["arguments"]["element"] == "4"
    assert "--remove" in adb.calls[-1]
    assert main(["nophone", "--config", str(config), "read"]) == 2


def test_a_bad_key_file_is_refused(tmp_path):
    bad = tmp_path / "key"
    bad.write_text("not a key")
    with pytest.raises(PhoneScreenError, match="64-character"):
        phone_screen.read_key(bad)
