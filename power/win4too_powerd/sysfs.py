"""Safe, reversible sysfs and userspace power backend for Win4too.

Design guarantees:
  - Captures original values before the first write to any sysfs path so every
    change can be reverted cleanly via `restore_all()`.
  - Never performs undocumented raw EC register writes.
  - Falls back conservatively when hardware capabilities (AMD P-State,
    platform_profile, AMDGPU DPM, ryzenadj, PCIe ASPM, Wi-Fi PM) are absent.
  - Supports `--sysfs-root` injection for deterministic unit testing and
    `--dry-run` mode for host inspection without touching live hardware.
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

from .profiles import PowerProfile

LOG = logging.getLogger("win4too_powerd.sysfs")


class SysfsPowerBackend:
    def __init__(
        self,
        sysfs_root: Path = Path("/sys"),
        state_file: Optional[Path] = None,
        dry_run: bool = False,
        enable_ryzenadj: bool = True,
    ) -> None:
        self.sysfs_root = sysfs_root
        self.state_file = state_file
        self.dry_run = dry_run
        self.enable_ryzenadj = enable_ryzenadj
        self.original_values: Dict[str, str] = {}
        self._load_state()

    def _load_state(self) -> None:
        if self.state_file and self.state_file.is_file():
            try:
                data = json.loads(self.state_file.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self.original_values = {str(k): str(v) for k, v in data.items()}
            except Exception as exc:
                LOG.warning("Could not load saved state from %s: %s", self.state_file, exc)

    def _save_state(self) -> None:
        if not self.state_file or self.dry_run:
            return
        try:
            self.state_file.parent.mkdir(parents=True, exist_ok=True)
            self.state_file.write_text(
                json.dumps(self.original_values, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
        except OSError as exc:
            LOG.warning("Could not persist original state to %s: %s", self.state_file, exc)

    def _read_text(self, path: Path) -> Optional[str]:
        try:
            return path.read_text(encoding="utf-8").strip()
        except OSError:
            return None

    def _write_reversible(self, path: Path, value: str, report: Dict[str, List[str]]) -> bool:
        key = str(path)
        if not path.exists():
            report["skipped"].append(f"{key} (not present)")
            return False

        current = self._read_text(path)
        if key not in self.original_values and current is not None:
            self.original_values[key] = current

        if self.dry_run:
            report["applied"].append(f"[dry-run] {key} = {value}")
            return True

        try:
            path.write_text(f"{value}\n", encoding="utf-8")
            report["applied"].append(f"{key} = {value}")
            return True
        except OSError as exc:
            report["skipped"].append(f"{key} ({exc.strerror or exc})")
            return False

    def detect_capabilities(self) -> Dict[str, Any]:
        cpu0 = self.sysfs_root / "devices/system/cpu/cpu0/cpufreq"
        pstate = self.sysfs_root / "devices/system/cpu/amd_pstate/status"
        boost = self.sysfs_root / "devices/system/cpu/cpufreq/boost"
        plat = self.sysfs_root / "firmware/acpi/platform_profile"
        aspm = self.sysfs_root / "module/pcie_aspm/parameters/policy"
        scx = self.sysfs_root / "kernel/sched_ext/state"
        amdgpu_dpm = list(self.sysfs_root.glob("class/drm/card*/device/power_dpm_force_performance_level"))

        return {
            "amd_pstate_status": self._read_text(pstate),
            "epp_supported": (cpu0 / "energy_performance_preference").exists(),
            "boost_supported": boost.exists(),
            "platform_profile_supported": plat.exists(),
            "amdgpu_dpm_nodes": [str(p) for p in amdgpu_dpm],
            "pcie_aspm_supported": aspm.exists(),
            "sched_ext_state": self._read_text(scx),
            "ryzenadj_available": bool(self.enable_ryzenadj and shutil.which("ryzenadj")),
            "iw_available": bool(shutil.which("iw")),
            "raw_ec_writes": False,
        }

    def read_telemetry(self) -> Dict[str, Any]:
        """Read safe, read-only battery and thermal telemetry if present."""
        battery: Dict[str, Any] = {}
        for bat in sorted(self.sysfs_root.glob("class/power_supply/BAT*")):
            cap = self._read_text(bat / "capacity")
            status = self._read_text(bat / "status")
            power_uw = self._read_text(bat / "power_now")
            if power_uw is None:
                cur_ua = self._read_text(bat / "current_now")
                volt_uv = self._read_text(bat / "voltage_now")
                if cur_ua and volt_uv and cur_ua.lstrip("-").isdigit() and volt_uv.isdigit():
                    power_w = round((abs(int(cur_ua)) * int(volt_uv)) / 1e12, 2)
                else:
                    power_w = None
            else:
                power_w = round(abs(int(power_uw)) / 1e6, 2) if power_uw.lstrip("-").isdigit() else None

            battery[bat.name] = {
                "status": status,
                "capacity_pct": int(cap) if cap and cap.isdigit() else None,
                "power_w": power_w,
            }

        temps_c: Dict[str, float] = {}
        for hwmon in sorted(self.sysfs_root.glob("class/hwmon/hwmon*")):
            name = self._read_text(hwmon / "name")
            t1 = self._read_text(hwmon / "temp1_input")
            if name and t1 and t1.lstrip("-").isdigit():
                temps_c[name] = round(int(t1) / 1000.0, 1)

        return {"battery": battery, "temperatures_c": temps_c}

    def apply_profile(self, profile: PowerProfile) -> Dict[str, Any]:
        """Apply a power profile with conservative fallbacks and state snapshotting."""
        report: Dict[str, List[str]] = {"applied": [], "skipped": [], "warnings": []}

        # 1. CPU boost
        boost_path = self.sysfs_root / "devices/system/cpu/cpufreq/boost"
        self._write_reversible(boost_path, "1" if profile.cpu_boost else "0", report)

        # 2. AMD P-State Energy Performance Preference (per CPU)
        epp_nodes = sorted(self.sysfs_root.glob("devices/system/cpu/cpu*/cpufreq/energy_performance_preference"))
        if not epp_nodes:
            report["skipped"].append("cpufreq/energy_performance_preference (no CPUs exposed)")
        for node in epp_nodes:
            self._write_reversible(node, profile.epp, report)

        # 3. ACPI platform_profile (check supported choices before writing)
        plat_path = self.sysfs_root / "firmware/acpi/platform_profile"
        choices_path = self.sysfs_root / "firmware/acpi/platform_profile_choices"
        if plat_path.exists():
            choices = (self._read_text(choices_path) or "").split()
            if not choices or profile.platform_profile in choices:
                self._write_reversible(plat_path, profile.platform_profile, report)
            else:
                report["skipped"].append(
                    f"platform_profile={profile.platform_profile} (choices: {choices})"
                )
        else:
            report["skipped"].append(f"{plat_path} (not present)")

        # 4. AMDGPU DPM performance level
        dpm_nodes = sorted(self.sysfs_root.glob("class/drm/card*/device/power_dpm_force_performance_level"))
        if not dpm_nodes:
            report["skipped"].append("amdgpu power_dpm_force_performance_level (not present)")
        for node in dpm_nodes:
            self._write_reversible(node, profile.gpu_dpm_level, report)

        # 5. PCIe ASPM policy
        aspm_path = self.sysfs_root / "module/pcie_aspm/parameters/policy"
        self._write_reversible(aspm_path, profile.pcie_aspm, report)

        # 6. Optional RyzenAdj SMU TDP limits (milliwatts)
        if self.enable_ryzenadj and shutil.which("ryzenadj"):
            cmd = [
                "ryzenadj",
                f"--stapm-limit={profile.target_tdp_w * 1000}",
                f"--fast-limit={profile.fast_tdp_w * 1000}",
                f"--slow-limit={profile.slow_tdp_w * 1000}",
            ]
            if self.dry_run:
                report["applied"].append(f"[dry-run] {' '.join(cmd)}")
            else:
                res = subprocess.run(cmd, capture_output=True, text=True, check=False)
                if res.returncode == 0:
                    report["applied"].append(" ".join(cmd))
                else:
                    report["warnings"].append(
                        f"ryzenadj failed (rc={res.returncode}): {res.stderr.strip() or res.stdout.strip()}"
                    )
        else:
            report["skipped"].append("ryzenadj (not installed or disabled; using sysfs fallback)")

        self._save_state()
        return {
            "profile": profile.name,
            "target_tdp_w": profile.target_tdp_w,
            "dry_run": self.dry_run,
            "report": report,
        }

    def restore_all(self) -> Dict[str, Any]:
        """Revert every sysfs path modified by win4too-powerd to its original value."""
        restored: List[str] = []
        failed: List[str] = []

        for key, orig_val in sorted(self.original_values.items()):
            path = Path(key)
            if not path.exists():
                failed.append(f"{key} (missing)")
                continue
            if self.dry_run:
                restored.append(f"[dry-run] {key} <- {orig_val}")
                continue
            try:
                path.write_text(f"{orig_val}\n", encoding="utf-8")
                restored.append(f"{key} <- {orig_val}")
            except OSError as exc:
                failed.append(f"{key} ({exc.strerror or exc})")

        return {"restored": restored, "failed": failed, "dry_run": self.dry_run}
