"""VictorHub by Victorious. Local commands for the VictorServer dashboard and PC wake."""

import argparse
import json
import sys
from pathlib import Path

from victorserver import dashboard, snapshot
from victorserver_web import Dashboard


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="action", required=True)
    status = commands.add_parser("status", help="read local host and optional Fleet status")
    status.add_argument("--json", action="store_true")
    web = commands.add_parser("web", help="serve the read-only dashboard on loopback")
    web.add_argument("--port", type=int, default=8788)
    for cmd in (status, web):
        cmd.add_argument("--fleet-dir", help="existing coordinator directory with admin.sock")
    wake = commands.add_parser("wake", allow_abbrev=False, help="send one local Wake-on-LAN packet")
    wake.add_argument("--confirm", choices=["wake-pc"], required=True)

    args = parser.parse_args(argv)
    try:
        if args.action == "wake":
            # No wake module or target is loaded by the web server.
            source = Path(__file__).resolve().parent.parent / "hub" / "src"
            if source.is_dir():
                sys.path.insert(0, str(source))
            from local_wake import request_wake
            print(json.dumps(request_wake(Path.home() / ".config" / "victorhub")))
        elif args.action == "status":
            data = snapshot(args.fleet_dir)
            print(json.dumps(data) if args.json else dashboard(data))
        else:
            if not 1024 <= args.port <= 65535 or args.port == 8787:
                parser.error("choose an unprivileged port other than the hub API port 8787")
            with Dashboard(port=args.port, fleet_dir=args.fleet_dir) as server:
                print(f"VictorHub · VictorServer at http://127.0.0.1:{server.server_port}/", flush=True)
                server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError) as exc:
        print(f"VictorHub: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
