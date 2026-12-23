"""Unit tests for win4too-powerd profiles, reversible sysfs writes, and IPC."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "power"))

from win4too_powerd.daemon import PowerDaemon  # noqa: E402
from win4too_powerd.profiles import load_profiles  # noqa: E402
from win4too_powerd.sysfs import SysfsPowerBackend  # noqa: E402


class TestWin4tooPowerd(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.sysfs = Path(self.tmp.name) / "sys"
        self.state_file = Path(self.tmp.name) / "state.json"

        # Populate a synthetic GPD Win 4 sysfs tree
        (self.sysfs / "devices/system/cpu/cpufreq").mkdir(parents=True)
        (self.sysfs / "devices/system/cpu/cpufreq/boost").write_text("1\n", encoding="utf-8")

        for cpu in ("cpu0", "cpu1"):
            d = self.sysfs / f"devices/system/cpu/{cpu}/cpufreq"
            d.mkdir(parents=True)
            (d / "energy_performance_preference").write_text("balance_performance\n", encoding="utf-8")

        (self.sysfs / "firmware/acpi").mkdir(parents=True)
        (self.sysfs / "firmware/acpi/platform_profile").write_text("balanced\n", encoding="utf-8")
        (self.sysfs / "firmware/acpi/platform_profile_choices").write_text(
            "low-power balanced performance\n", encoding="utf-8"
        )

        (self.sysfs / "class/drm/card0/device").mkdir(parents=True)
        (self.sysfs / "class/drm/card0/device/power_dpm_force_performance_level").write_text(
            "auto\n", encoding="utf-8"
        )

        (self.sysfs / "module/pcie_aspm/parameters").mkdir(parents=True)
        (self.sysfs / "module/pcie_aspm/parameters/policy").write_text("default\n", encoding="utf-8")

        (self.sysfs / "class/power_supply/BAT0").mkdir(parents=True)
        (self.sysfs / "class/power_supply/BAT0/status").write_text("Discharging\n", encoding="utf-8")
        (self.sysfs / "class/power_supply/BAT0/capacity").write_text("82\n", encoding="utf-8")
        (self.sysfs / "class/power_supply/BAT0/power_now").write_text("9500000\n", encoding="utf-8")

        self.default_name, self.profiles = load_profiles(REPO_ROOT / "power/config/profiles.json")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_four_profiles_loaded_with_expected_ranges(self) -> None:
        self.assertEqual(set(self.profiles.keys()), {"retro", "portable", "balanced", "performance"})
        self.assertEqual(self.profiles["retro"].apu_power_range_w, (4, 6))
        self.assertEqual(self.profiles["portable"].apu_power_range_w, (7, 10))
        self.assertEqual(self.profiles["balanced"].apu_power_range_w, (12, 15))
        self.assertEqual(self.profiles["performance"].apu_power_range_w, (20, 28))

    def test_apply_profile_and_reversible_restore(self) -> None:
        backend = SysfsPowerBackend(
            sysfs_root=self.sysfs,
            state_file=self.state_file,
            dry_run=False,
            enable_ryzenadj=False,
        )
        daemon = PowerDaemon(backend=backend, profiles=self.profiles, default_profile=self.default_name)

        resp = daemon.handle_request({"action": "set_profile", "profile": "retro"})
        self.assertTrue(resp["ok"])
        self.assertEqual((self.sysfs / "devices/system/cpu/cpufreq/boost").read_text().strip(), "0")
        self.assertEqual(
            (self.sysfs / "devices/system/cpu/cpu0/cpufreq/energy_performance_preference").read_text().strip(),
            "power",
        )
        self.assertEqual(
            (self.sysfs / "class/drm/card0/device/power_dpm_force_performance_level").read_text().strip(),
            "low",
        )
        self.assertEqual(
            (self.sysfs / "module/pcie_aspm/parameters/policy").read_text().strip(),
            "powersupersave",
        )

        # Restore should revert every modified file to its pre-daemon value
        restore_resp = daemon.handle_request({"action": "restore"})
        self.assertTrue(restore_resp["ok"])
        self.assertEqual(restore_resp["failed"], [])
        self.assertEqual((self.sysfs / "devices/system/cpu/cpufreq/boost").read_text().strip(), "1")
        self.assertEqual(
            (self.sysfs / "devices/system/cpu/cpu0/cpufreq/energy_performance_preference").read_text().strip(),
            "balance_performance",
        )
        self.assertEqual(
            (self.sysfs / "class/drm/card0/device/power_dpm_force_performance_level").read_text().strip(),
            "auto",
        )
        self.assertEqual(
            (self.sysfs / "module/pcie_aspm/parameters/policy").read_text().strip(),
            "default",
        )

    def test_conservative_fallback_when_sysfs_missing(self) -> None:
        empty_sysfs = Path(self.tmp.name) / "empty_sys"
        empty_sysfs.mkdir()
        backend = SysfsPowerBackend(sysfs_root=empty_sysfs, dry_run=False, enable_ryzenadj=False)
        daemon = PowerDaemon(backend=backend, profiles=self.profiles, default_profile=self.default_name)

        resp = daemon.handle_request({"action": "set_profile", "profile": "portable"})
        self.assertTrue(resp["ok"])
        self.assertEqual(resp["report"]["applied"], [])
        self.assertGreater(len(resp["report"]["skipped"]), 0)

    def test_status_and_telemetry(self) -> None:
        backend = SysfsPowerBackend(sysfs_root=self.sysfs, dry_run=True, enable_ryzenadj=False)
        daemon = PowerDaemon(backend=backend, profiles=self.profiles, default_profile=self.default_name)

        status = daemon.handle_request({"action": "status"})
        self.assertTrue(status["ok"])
        self.assertFalse(status["capabilities"]["raw_ec_writes"])
        self.assertEqual(status["telemetry"]["battery"]["BAT0"]["capacity_pct"], 82)
        self.assertEqual(status["telemetry"]["battery"]["BAT0"]["power_w"], 9.5)


if __name__ == "__main__":
    unittest.main()
