"""Command line for the portable mesh client."""

from __future__ import annotations

import argparse
import json
import time

from .client import MeshClient, MeshError


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="phbclient", description="Portable PHB mesh client")
    parser.add_argument("--url", default="http://127.0.0.1:7070")
    parser.add_argument("--token")
    parser.add_argument("--timeout", type=float, default=10.0)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("health")
    sub.add_parser("peers")
    sub.add_parser("state")
    watch = sub.add_parser("watch")
    watch.add_argument("--interval", type=float, default=5.0)
    push = sub.add_parser("push")
    push.add_argument("file", help="signed envelope JSON")
    doc = sub.add_parser("doctor")
    doc.add_argument("--api")
    doc.add_argument("--tunnel-file")
    doc.add_argument("--max-age", type=float, default=120.0)
    doc.add_argument("--min-peers", type=int, default=1)
    args = parser.parse_args(argv)

    try:
        client = MeshClient(args.url, args.timeout, args.token)
        if args.cmd == "health":
            print(json.dumps(client.health(), indent=2))
        elif args.cmd == "peers":
            print(json.dumps(client.peers(), indent=2))
        elif args.cmd == "state":
            print(json.dumps(client.state(), indent=2))
        elif args.cmd == "watch":
            while True:
                print(json.dumps(client.state(), indent=2))
                time.sleep(args.interval)
        elif args.cmd == "push":
            with open(args.file, "r", encoding="utf-8") as fh:
                envelope = json.load(fh)
            print(json.dumps(client.push(envelope), indent=2))
        elif args.cmd == "doctor":
            from .doctor import doctor

            report = doctor(args.url, args.api, args.tunnel_file, args.timeout, args.max_age, args.min_peers)
            print(json.dumps(report, indent=2))
            return 0 if report["ok"] else 1
    except (MeshError, ValueError) as exc:
        print("error:", exc)
        return 1
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
