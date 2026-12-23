#!/usr/bin/env python3
"""Validate a Linux kernel .config or fragment against required Win4too drivers.

Exit codes:
  0 - All required symbols are satisfied.
  1 - One or more required symbols are missing or mismatched.
  2 - Usage / file error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple


def parse_kconfig(path: Path) -> Dict[str, str]:
    """Parse a Kconfig .config or fragment file into {CONFIG_FOO: value}."""
    values: Dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# CONFIG_") and line.endswith(" is not set"):
            sym = line[2 : -len(" is not set")].strip()
            values[sym] = "n"
            continue
        if line.startswith("#"):
            continue
        if "=" in line:
            sym, val = line.split("=", 1)
            values[sym.strip()] = val.strip()
    return values


def parse_requirements(path: Path) -> List[Tuple[str, str]]:
    """Parse required-drivers.txt into [(CONFIG_FOO, expected)]."""
    reqs: List[Tuple[str, str]] = []
    for lineno, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise ValueError(f"{path}:{lineno}: invalid requirement line: {line!r}")
        sym, expected = line.split("=", 1)
        sym = sym.strip()
        expected = expected.strip()
        if expected not in {"y", "m", "n", "any"}:
            raise ValueError(f"{path}:{lineno}: unsupported expectation {expected!r}")
        reqs.append((sym, expected))
    return reqs


def validate(config_map: Dict[str, str], reqs: List[Tuple[str, str]]) -> Tuple[List[dict], List[dict]]:
    """Return (passed, failed) lists of check dictionaries."""
    passed: List[dict] = []
    failed: List[dict] = []
    for sym, expected in reqs:
        actual = config_map.get(sym, "missing")
        ok = False
        if expected == "any":
            ok = actual in {"y", "m"}
        else:
            ok = actual == expected
        entry = {"symbol": sym, "expected": expected, "actual": actual, "ok": ok}
        (passed if ok else failed).append(entry)
    return passed, failed


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate kernel config for GPD Win 4 required drivers.")
    parser.add_argument("--config", required=True, type=Path, help="Path to kernel .config or fragment.")
    parser.add_argument("--required", required=True, type=Path, help="Path to required-drivers.txt.")
    parser.add_argument("--json", action="store_true", dest="json_output", help="Emit JSON report.")
    args = parser.parse_args(argv)

    if not args.config.is_file():
        print(f"ERROR: config file not found: {args.config}", file=sys.stderr)
        return 2
    if not args.required.is_file():
        print(f"ERROR: required-drivers file not found: {args.required}", file=sys.stderr)
        return 2

    config_map = parse_kconfig(args.config)
    reqs = parse_requirements(args.required)
    passed, failed = validate(config_map, reqs)

    if args.json_output:
        print(
            json.dumps(
                {
                    "config": str(args.config),
                    "required": str(args.required),
                    "passed_count": len(passed),
                    "failed_count": len(failed),
                    "passed": passed,
                    "failed": failed,
                },
                indent=2,
            )
        )
    else:
        print(f"Validated {len(reqs)} required symbols against {args.config}: "
              f"{len(passed)} passed, {len(failed)} failed.")
        for item in failed:
            print(f"  FAIL: {item['symbol']} expected={item['expected']} actual={item['actual']}")

    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
