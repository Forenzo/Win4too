"""Power profile loading and validation for Win4too."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

VALID_EPP = {"default", "performance", "balance_performance", "balance_power", "power"}
VALID_GPU_DPM = {"auto", "low", "high", "manual"}
VALID_ASPM = {"default", "performance", "powersave", "powersupersave"}

# Hard safety clamp for experimental GPD Win 4 (7640U) TDP targets
MIN_SAFE_TDP_W = 4
MAX_SAFE_TDP_W = 28


@dataclass(frozen=True)
class PowerProfile:
    name: str
    label: str
    description: str
    apu_power_range_w: Tuple[int, int]
    target_tdp_w: int
    fast_tdp_w: int
    slow_tdp_w: int
    cpu_boost: bool
    epp: str
    platform_profile: str
    gpu_dpm_level: str
    scheduler: str
    scheduler_mode: str
    pcie_aspm: str
    wifi_power_save: bool
    usb_autosuspend: bool
    display_refresh_hz: int
    brightness_hint_pct: int

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "label": self.label,
            "description": self.description,
            "apu_power_range_w": list(self.apu_power_range_w),
            "target_tdp_w": self.target_tdp_w,
            "fast_tdp_w": self.fast_tdp_w,
            "slow_tdp_w": self.slow_tdp_w,
            "cpu_boost": self.cpu_boost,
            "epp": self.epp,
            "platform_profile": self.platform_profile,
            "gpu_dpm_level": self.gpu_dpm_level,
            "scheduler": self.scheduler,
            "scheduler_mode": self.scheduler_mode,
            "pcie_aspm": self.pcie_aspm,
            "wifi_power_save": self.wifi_power_save,
            "usb_autosuspend": self.usb_autosuspend,
            "display_refresh_hz": self.display_refresh_hz,
            "brightness_hint_pct": self.brightness_hint_pct,
        }


def default_profiles_path() -> Path:
    etc_path = Path("/etc/win4too/profiles.json")
    if etc_path.is_file():
        return etc_path
    return Path(__file__).resolve().parent.parent / "config" / "profiles.json"


def load_profiles(path: Path | None = None) -> Tuple[str, Dict[str, PowerProfile]]:
    """Load and validate profiles from JSON. Returns (default_profile_name, profiles_dict)."""
    target = path or default_profiles_path()
    raw = json.loads(target.read_text(encoding="utf-8"))
    profiles_raw = raw.get("profiles", {})
    if not profiles_raw:
        raise ValueError(f"No profiles defined in {target}")

    profiles: Dict[str, PowerProfile] = {}
    for name, cfg in profiles_raw.items():
        lo, hi = cfg["apu_power_range_w"]
        tdp = int(cfg["target_tdp_w"])
        fast = int(cfg["fast_tdp_w"])
        slow = int(cfg["slow_tdp_w"])

        if not (MIN_SAFE_TDP_W <= lo <= hi <= MAX_SAFE_TDP_W):
            raise ValueError(f"Profile {name!r} range [{lo}, {hi}] outside safe bounds [{MIN_SAFE_TDP_W}, {MAX_SAFE_TDP_W}]")
        if not (MIN_SAFE_TDP_W <= tdp <= MAX_SAFE_TDP_W):
            raise ValueError(f"Profile {name!r} target_tdp_w={tdp} outside safe bounds")
        if cfg["epp"] not in VALID_EPP:
            raise ValueError(f"Profile {name!r} invalid EPP {cfg['epp']!r}")
        if cfg["gpu_dpm_level"] not in VALID_GPU_DPM:
            raise ValueError(f"Profile {name!r} invalid gpu_dpm_level {cfg['gpu_dpm_level']!r}")
        if cfg["pcie_aspm"] not in VALID_ASPM:
            raise ValueError(f"Profile {name!r} invalid pcie_aspm {cfg['pcie_aspm']!r}")

        profiles[name] = PowerProfile(
            name=name,
            label=str(cfg["label"]),
            description=str(cfg["description"]),
            apu_power_range_w=(int(lo), int(hi)),
            target_tdp_w=tdp,
            fast_tdp_w=min(fast, MAX_SAFE_TDP_W),
            slow_tdp_w=min(slow, MAX_SAFE_TDP_W),
            cpu_boost=bool(cfg["cpu_boost"]),
            epp=str(cfg["epp"]),
            platform_profile=str(cfg["platform_profile"]),
            gpu_dpm_level=str(cfg["gpu_dpm_level"]),
            scheduler=str(cfg["scheduler"]),
            scheduler_mode=str(cfg["scheduler_mode"]),
            pcie_aspm=str(cfg["pcie_aspm"]),
            wifi_power_save=bool(cfg["wifi_power_save"]),
            usb_autosuspend=bool(cfg["usb_autosuspend"]),
            display_refresh_hz=int(cfg["display_refresh_hz"]),
            brightness_hint_pct=int(cfg["brightness_hint_pct"]),
        )

    default_name = str(raw.get("default_profile", "balanced"))
    if default_name not in profiles:
        default_name = next(iter(profiles))
    return default_name, profiles
