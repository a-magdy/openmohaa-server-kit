#!/usr/bin/env python3

"""
Minimal server status query — compact MOHAA server information.
"""

import argparse
import sys
import os
from lib import load_env_file, send_status_query, parse_server_response, DEFAULT_PORT


def main():
    load_env_file()

    parser = argparse.ArgumentParser(description=__doc__.strip())
    parser.add_argument("server", nargs="?", default=os.environ.get("RCON_SERVER"))
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--attempts", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=5)
    parser.add_argument("--interval", type=float, default=1)
    parser.add_argument(
        "--quiet", action="store_true", help="Suppress successful output"
    )
    args = parser.parse_args()
    if not args.server:
        parser.error("provide a server address or set RCON_SERVER")
    if args.port is None:
        env_port = os.environ.get("RCON_PORT", str(DEFAULT_PORT))
        try:
            args.port = int(env_port)
        except ValueError:
            parser.error(f"RCON_PORT must be a number, got {env_port!r}")
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")

    try:
        received = send_status_query(
            args.server,
            args.port,
            timeout=args.timeout,
            attempts=args.attempts,
            interval=args.interval,
        )
        server_info, players = parse_server_response(received)
        if not server_info.get("mapname"):
            raise ValueError("Malformed status response")
        if args.quiet:
            return

        print(f"{server_info.get('sv_hostname', 'Unknown')}")
        print(f"Map: {server_info.get('mapname', 'Unknown')}")
        print(f"Players: {len(players)}/{server_info.get('sv_maxclients', '?')}")

        for player in players:
            print(f"  {player['name']} ({player['score']})")

    except Exception as e:  # any failure is a failed status check
        print(f"Failed to get server status: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
