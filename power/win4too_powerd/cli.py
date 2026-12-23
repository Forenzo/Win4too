"""CLI client (`win4too-powerctl`) for controlling win4too-powerd or running standalone."""

from __future__ import annotations

import argparse
import json
import socket
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from .daemon import PowerDaemon
from .profiles import load_profiles
from .sysfs import SysfsPowerBackend


def send_ipc(socket_path: Path, payload: Dict[str, Any]) -> Dict[str, Any]:
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.settimeout(3.0)
        sock.connect(str(socket_path))
        sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
        data = b""
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                break
            data += chunk
            if b"\n" in chunk:
                break
    return json.loads(data.decode("utf-8").strip())


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Control Win4too power profiles and query telemetry.")
    parser.add_argument("--socket", type=Path, default=Path("/run/win4too-powerd.sock"))
    parser.add_argument("--profiles", type=Path, default=None)
    parser.add_argument("--sysfs-root", type=Path, default=Path("/sys"))
    parser.add_argument("--dry-run", action="store_true", help="Run locally in dry-run mode without daemon")
    parser.add_argument("--standalone", action="store_true", help="Apply directly without daemon socket")

    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="Show active profile, capabilities, and telemetry")
    sub.add_parser("list-profiles", help="List available power profiles")
    p_set = sub.add_parser("set-profile", help="Activate a power profile")
    p_set.add_argument("profile", choices=["retro", "portable", "balanced", "performance"])
    p_game = sub.add_parser("game-mode", help="Toggle game mode hint for shell/powerd")
    p_game.add_argument("state", choices=["on", "off"])
    sub.add_parser("restore", help="Revert all modified sysfs settings")

    args = parser.parse_args(argv)

    if args.command == "status":
        req: Dict[str, Any] = {"action": "status"}
    elif args.command == "list-profiles":
        req = {"action": "list_profiles"}
    elif args.command == "set-profile":
        req = {"action": "set_profile", "profile": args.profile}
    elif args.command == "game-mode":
        req = {"action": "set_game_mode", "active": args.state == "on"}
    elif args.command == "restore":
        req = {"action": "restore"}
    else:
        return 2

    if args.dry_run or args.standalone or not args.socket.exists():
        default_name, profiles = load_profiles(args.profiles)
        backend = SysfsPowerBackend(sysfs_root=args.sysfs_root, dry_run=args.dry_run)
        local = PowerDaemon(backend=backend, profiles=profiles, default_profile=default_name)
        resp = local.handle_request(req)
    else:
        resp = send_ipc(args.socket, req)

    print(json.dumps(resp, indent=2))
    return 0 if resp.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
