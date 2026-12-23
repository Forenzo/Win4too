"""Unit tests for kernel configuration fragments and driver validation."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

spec = importlib.util.spec_from_file_location(
    "validate_config", REPO_ROOT / "kernel/scripts/validate-config.py"
)
assert spec and spec.loader
validate_config = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate_config)


class TestKernelConfigs(unittest.TestCase):
    def test_experimental_win4_config_satisfies_required_drivers(self) -> None:
        cfg = validate_config.parse_kconfig(REPO_ROOT / "kernel/configs/win4-7640u-cachyos.config")
        reqs = validate_config.parse_requirements(REPO_ROOT / "kernel/configs/required-drivers.txt")
        passed, failed = validate_config.validate(cfg, reqs)
        self.assertEqual(failed, [], f"Failed driver checks: {failed}")
        self.assertGreaterEqual(len(passed), 20)

    def test_overlay_kernel_fragments_match_source_configs(self) -> None:
        for fname in ("win4-7640u-cachyos.config", "win4-recovery.config"):
            src = (REPO_ROOT / "kernel/configs" / fname).read_text(encoding="utf-8")
            dst = (
                REPO_ROOT / "overlay/sys-kernel/win4too-kernel-config/files" / fname
            ).read_text(encoding="utf-8")
            self.assertEqual(src, dst, f"Overlay copy of {fname} drifted from kernel/configs/{fname}")

    def test_recovery_config_is_conservative(self) -> None:
        cfg = validate_config.parse_kconfig(REPO_ROOT / "kernel/configs/win4-recovery.config")
        self.assertEqual(cfg.get("CONFIG_PREEMPT_VOLUNTARY"), "y")
        self.assertEqual(cfg.get("CONFIG_BLK_DEV_NVME"), "y")
        self.assertEqual(cfg.get("CONFIG_EXT4_FS"), "y")
        self.assertNotIn("CONFIG_LTO_CLANG_THIN", cfg)


if __name__ == "__main__":
    unittest.main()
