"""Unit tests verifying upstream/pins.json integrity and schema."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SHA_RE = re.compile(r"^[0-9a-f]{40}$")


class TestUpstreamPins(unittest.TestCase):
    def test_pins_schema_and_commit_hashes(self) -> None:
        data = json.loads((REPO_ROOT / "upstream/pins.json").read_text(encoding="utf-8"))
        deps = data["dependencies"]
        required_deps = {
            "cachyos-kernels-overlay",
            "cachyos-linux",
            "cachyos-linux-cachyos",
            "cachyos-kernel-patches",
            "sched-ext-scx",
            "ryzenadj",
            "hhd",
            "inputplumber",
            "gpd-win-tricks",
        }
        self.assertTrue(required_deps.issubset(deps.keys()))

        for name, entry in deps.items():
            self.assertTrue(entry["repository"].startswith("https://"), f"{name} invalid repo URL")
            self.assertRegex(entry["commit"], SHA_RE, f"{name} commit is not a 40-char SHA")
            self.assertTrue(entry.get("license"), f"{name} missing license")
            self.assertTrue(entry.get("role"), f"{name} missing role")


if __name__ == "__main__":
    unittest.main()
