"""Control a docked phone's screen over the USB cable (droidcommand-AI "Dock mode").

UNTESTED ON HARDWARE.

The phone's endpoint listens only on its own loopback address. ``adb forward`` is the way in, so
the Pi must be authorised for USB debugging on that phone, and every request carries the phone's
dock key. Nothing here listens on the network: the forwarded port is bound to the Pi's loopback,
and the hub's web API does not expose it.

The phone decides what may run. Passwords, sign-in codes, payments and buttons such as Send or
Publish come back as "this step is theirs".

``pyra-phone DEVICE mcp`` is a stdio MCP server for an agent running on the Pi; the other
commands are for trying it by hand.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any, TextIO

from .config import load_config
from .power import Runner, default_runner

#: Port of the phone's MCP endpoint. Its Host check expects this number, whatever the Pi forwards.
PHONE_PORT = 47821
_KEY = re.compile(r"^[0-9a-f]{64}$")
#: A read can take a few seconds on an old phone.
HTTP_TIMEOUT_S = 40.0


class PhoneScreenError(RuntimeError):
    pass


def read_key(path: str | Path) -> str:
    try:
        key = Path(path).expanduser().read_text().strip()
    except OSError as e:
        raise PhoneScreenError(f"cannot read the dock key file: {e}") from e
    if not _KEY.match(key):
        raise PhoneScreenError("the dock key file must hold the 64-character key from the phone")
    return key


def _http_post(url: str, headers: dict[str, str], body: bytes) -> tuple[int, bytes]:
    # No proxy: the address is the Pi's own loopback.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with opener.open(request, timeout=HTTP_TIMEOUT_S) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


Post = Callable[[str, dict[str, str], bytes], tuple[int, bytes]]


class PhoneLink:
    """One phone over one ``adb forward``."""

    def __init__(
        self,
        serial: str,
        key: str,
        adb: str = "adb",
        runner: Runner = default_runner,
        post: Post = _http_post,
    ) -> None:
        self.serial, self.key, self.adb = serial, key, adb
        self.runner, self.post = runner, post
        self._port: int | None = None
        self._id = 0

    def _adb(self, *args: str) -> str:
        argv = [self.adb, "-s", self.serial, *args]
        try:
            r = self.runner(argv, 20.0)
        except Exception as e:  # OSError or a timeout from subprocess
            raise PhoneScreenError(f"adb failed: {e}") from e
        if r.returncode != 0:
            raise PhoneScreenError(f"adb exit {r.returncode}: {(r.stderr or r.stdout).strip()}")
        return r.stdout

    def port(self) -> int:
        if self._port is None:
            out = self._adb("forward", "tcp:0", f"tcp:{PHONE_PORT}").strip()
            if not out.isdigit():
                raise PhoneScreenError(f"adb did not report a forwarded port: {out!r}")
            self._port = int(out)
        return self._port

    def close(self) -> None:
        port, self._port = self._port, None
        if port is not None:
            try:
                self._adb("forward", "--remove", f"tcp:{port}")
            except PhoneScreenError:
                pass  # the cable is gone, and the forward with it

    def send(self, message: str) -> str:
        """Posts one JSON-RPC message. Returns the reply, or "" when none is due.

        A failed request is never sent again: a tap may already have happened.
        """
        headers = {
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Host": f"127.0.0.1:{PHONE_PORT}",
        }
        try:
            status, body = self.post(
                f"http://127.0.0.1:{self.port()}/mcp", headers, message.encode()
            )
        except (OSError, ValueError) as e:
            self.close()
            raise PhoneScreenError(
                "the phone did not answer. Check the cable and that Dock mode is on "
                f"in DroidCommand AI ({e})"
            ) from e
        if status == 401:
            raise PhoneScreenError("the phone refused the dock key. Copy it again from the phone")
        if status == 202:
            return ""
        if not body:
            raise PhoneScreenError(f"the phone answered HTTP {status}")
        return body.decode("utf-8", "replace")

    def call(self, tool: str, arguments: dict[str, Any]) -> tuple[bool, str]:
        """Calls one tool. Returns (refused, text)."""
        self._id += 1
        reply = self.send(
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": self._id,
                    "method": "tools/call",
                    "params": {"name": tool, "arguments": arguments},
                }
            )
        )
        try:
            data = json.loads(reply)
            if "error" in data:
                return True, str(data["error"].get("message", "error"))
            result = data["result"]
            text = "\n".join(c.get("text", "") for c in result["content"])
            return bool(result.get("isError")), text
        except (ValueError, KeyError, TypeError) as e:
            raise PhoneScreenError("the phone sent a reply this hub cannot read") from e


def bridge_stdio(link: PhoneLink, lines: Iterable[str], out: TextIO) -> None:
    """MCP stdio transport: one JSON-RPC message per line, forwarded to the phone."""
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            reply = link.send(line)
        except PhoneScreenError as e:
            try:
                message_id = json.loads(line).get("id")
            except (ValueError, AttributeError):
                message_id = None
            if message_id is None:
                continue
            reply = json.dumps(
                {"jsonrpc": "2.0", "id": message_id, "error": {"code": -32000, "message": str(e)}}
            )
        if reply:
            out.write(reply.replace("\n", " ") + "\n")
            out.flush()


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pyra-phone", description="Control a docked phone's screen over USB."
    )
    p.add_argument("device", help="device id from the [devices.<id>] table of the hub config")
    p.add_argument("--config", help="hub config file (default: $PYRA_CONFIG or /etc/pyra-claw)")
    p.add_argument("--serial", help="adb serial, overriding the config")
    p.add_argument("--key-file", help="file holding the phone's dock key, overriding the config")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("mcp", help="stdio MCP server for an agent on this computer")
    sub.add_parser("read", help="show the screen as numbered elements")
    for name, arg, text in (
        ("tap", "element", "tap an element number from `read`"),
        ("type", "text", "type into the focused field"),
        ("open", "package", "open an app by package name"),
    ):
        c = sub.add_parser(name, help=text)
        c.add_argument(arg)
    sub.add_parser("scroll", help="scroll").add_argument("direction", choices=["up", "down"])
    sub.add_parser("home", help="press Home")
    sub.add_parser("back", help="press Back")
    sub.add_parser("screen", help="turn the panel on or off").add_argument(
        "panel", choices=["on", "off"]
    )
    sub.add_parser("end", help="end the session")
    return p


def _request(args: argparse.Namespace) -> tuple[str, dict[str, Any]]:
    if args.command == "read":
        return "phone_read_screen", {}
    if args.command == "end":
        return "phone_end", {}
    if args.command == "screen":
        return "phone_screen", {"panel": args.panel}
    action = {"open": "open_app"}.get(args.command, args.command)
    fields: dict[str, Any] = {"action": action, "reason": "asked on the dock computer"}
    for name in ("element", "text", "package", "direction"):
        value = getattr(args, name, None)
        if value is not None:
            fields[name] = value
    return "phone_act", fields


def link_for(args: argparse.Namespace, runner: Runner = default_runner) -> PhoneLink:
    serial, key_file, adb = args.serial, args.key_file, "adb"
    if not serial or not key_file:
        cfg = load_config(args.config)
        device = cfg.devices.get(args.device)
        screen = device.screen if device else {}
        serial = serial or screen.get("serial")
        key_file = key_file or screen.get("key_file")
        adb = screen.get("binary", adb)
    if not serial or not key_file:
        raise PhoneScreenError(
            f'{args.device}: add screen = {{ serial = "...", key_file = "..." }} to its '
            "[devices] table, or pass --serial and --key-file"
        )
    return PhoneLink(serial, read_key(key_file), adb=adb, runner=runner)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        link = link_for(args)
    except (PhoneScreenError, OSError, ValueError, TypeError) as e:
        print(e, file=sys.stderr)
        return 2
    try:
        if args.command == "mcp":
            bridge_stdio(link, sys.stdin, sys.stdout)
            return 0
        # `read` then `tap` are two runs of this program; the phone keeps the session between them.
        refused, text = link.call(*_request(args))
        print(text)
        return 1 if refused else 0
    except PhoneScreenError as e:
        print(e, file=sys.stderr)
        return 2
    finally:
        link.close()


if __name__ == "__main__":
    sys.exit(main())
