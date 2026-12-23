"""Standalone Win4too power management daemon with Unix socket JSON-RPC IPC."""

from __future__ import annotations

import argparse
import json
import logging
import os
import signal
import socket
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import __version__
from .profiles import PowerProfile, load_profiles
from .sysfs import SysfsPowerBackend

LOG = logging.getLogger("win4too_powerd")


class PowerDaemon:
    def __init__(
        self,
        backend: SysfsPowerBackend,
        profiles: Dict[str, PowerProfile],
        default_profile: str,
        socket_path: Path = Path("/run/win4too-powerd.sock"),
        restore_on_exit: bool = True,
    ) -> None:
        self.backend = backend
        self.profiles = profiles
        self.active_profile: Optional[str] = None
        self.default_profile = default_profile
        self.socket_path = socket_path
        self.restore_on_exit = restore_on_exit
        self.game_mode: bool = False
        self._running: bool = False

    def handle_request(self, req: Dict[str, Any]) -> Dict[str, Any]:
        action = req.get("action")

        if action == "status":
            return {
                "ok": True,
                "version": __version__,
                "active_profile": self.active_profile,
                "game_mode": self.game_mode,
                "capabilities": self.backend.detect_capabilities(),
                "telemetry": self.backend.read_telemetry(),
            }

        if action == "list_profiles":
            return {
                "ok": True,
                "default_profile": self.default_profile,
                "active_profile": self.active_profile,
                "profiles": {k: v.to_dict() for k, v in self.profiles.items()},
            }

        if action == "set_profile":
            name = str(req.get("profile", "")).strip().lower()
            if name not in self.profiles:
                return {
                    "ok": False,
                    "error": f"Unknown profile {name!r}. Available: {sorted(self.profiles)}",
                }
            result = self.backend.apply_profile(self.profiles[name])
            self.active_profile = name
            return {"ok": True, **result}

        if action == "set_game_mode":
            self.game_mode = bool(req.get("active", False))
            return {"ok": True, "game_mode": self.game_mode}

        if action == "restore":
            result = self.backend.restore_all()
            self.active_profile = None
            return {"ok": True, **result}

        return {"ok": False, "error": f"Unsupported action: {action!r}"}

    def serve_forever(self) -> None:
        self.socket_path.parent.mkdir(parents=True, exist_ok=True)
        if self.socket_path.exists():
            self.socket_path.unlink()

        # Apply default profile on startup
        if self.default_profile in self.profiles:
            self.handle_request({"action": "set_profile", "profile": self.default_profile})

        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        srv.bind(str(self.socket_path))
        os.chmod(self.socket_path, 0o660)
        srv.listen(8)
        srv.settimeout(1.0)
        self._running = True

        def _stop(_signum: int, _frame: Any) -> None:
            self._running = False

        signal.signal(signal.SIGTERM, _stop)
        signal.signal(signal.SIGINT, _stop)

        LOG.info("win4too-powerd %s listening on %s", __version__, self.socket_path)
        try:
            while self._running:
                try:
                    conn, _ = srv.accept()
                except socket.timeout:
                    continue
                with conn:
                    raw = conn.recv(65536).decode("utf-8", errors="replace").strip()
                    if not raw:
                        continue
                    try:
                        req = json.loads(raw)
                        resp = self.handle_request(req)
                    except json.JSONDecodeError as exc:
                        resp = {"ok": False, "error": f"Invalid JSON: {exc}"}
                    conn.sendall((json.dumps(resp) + "\n").encode("utf-8"))
        finally:
            srv.close()
            if self.socket_path.exists():
                self.socket_path.unlink()
            if self.restore_on_exit:
                LOG.info("Restoring original sysfs state on shutdown")
                self.backend.restore_all()


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Win4too standalone power management daemon.")
    parser.add_argument("--profiles", type=Path, default=None, help="Path to profiles.json")
    parser.add_argument("--socket", type=Path, default=Path("/run/win4too-powerd.sock"))
    parser.add_argument("--state-file", type=Path, default=Path("/var/lib/win4too/powerd-original-state.json"))
    parser.add_argument("--sysfs-root", type=Path, default=Path("/sys"))
    parser.add_argument("--dry-run", action="store_true", help="Do not write to sysfs or call ryzenadj")
    parser.add_argument("--no-ryzenadj", action="store_true", help="Disable optional ryzenadj backend")
    parser.add_argument("--no-restore-on-exit", action="store_true")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    default_name, profiles = load_profiles(args.profiles)
    backend = SysfsPowerBackend(
        sysfs_root=args.sysfs_root,
        state_file=args.state_file,
        dry_run=args.dry_run,
        enable_ryzenadj=not args.no_ryzenadj,
    )
    daemon = PowerDaemon(
        backend=backend,
        profiles=profiles,
        default_profile=default_name,
        socket_path=args.socket,
        restore_on_exit=not args.no_restore_on_exit,
    )
    daemon.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
