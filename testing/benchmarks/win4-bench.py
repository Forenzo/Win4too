#!/usr/bin/env python3
"""Win4too Reproducible GPD Win 4 Performance & Battery Benchmarking Harness.

Records standardized telemetry directly on a GPD Win 4 (or in `--dry-run` mode
for CI/schema verification). Never fabricates hardware results: every output
explicitly records `verification_level` ("simulated" vs "hardware_verified").
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import statistics
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SUPPORTED_TDPS_W = (5, 8, 12, 15, 20, 28)
COMPARISON_TARGETS = (
    "win4too-original",
    "cachyos-handheld",
    "bazzite",
    "win4too-optimized",
)


def _read_text(path: Path) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return None


def read_cpu_stat() -> Tuple[int, int]:
    """Return (idle_jiffies, total_jiffies) from /proc/stat."""
    text = _read_text(Path("/proc/stat"))
    if not text:
        return 0, 0
    for line in text.splitlines():
        if line.startswith("cpu "):
            parts = [int(x) for x in line.split()[1:9]]
            idle = parts[3] + (parts[4] if len(parts) > 4 else 0)
            return idle, sum(parts)
    return 0, 0


def sample_telemetry(sysfs_root: Path = Path("/sys")) -> Dict[str, Any]:
    """Collect one instantaneous telemetry sample from sysfs and /proc."""
    # CPU frequencies (MHz)
    cpu_freqs: List[float] = []
    for p in sorted(sysfs_root.glob("devices/system/cpu/cpu*/cpufreq/scaling_cur_freq")):
        val = _read_text(p)
        if val and val.isdigit():
            cpu_freqs.append(int(val) / 1000.0)

    # GPU frequency & APU power via amdgpu hwmon
    gpu_freq_mhz: Optional[float] = None
    apu_power_w: Optional[float] = None
    temps_c: Dict[str, float] = {}
    for hw in sorted(sysfs_root.glob("class/hwmon/hwmon*")):
        name = _read_text(hw / "name")
        if not name:
            continue
        t1 = _read_text(hw / "temp1_input")
        if t1 and t1.lstrip("-").isdigit():
            temps_c[name] = round(int(t1) / 1000.0, 2)
        if name == "amdgpu":
            f1 = _read_text(hw / "freq1_input")
            if f1 and f1.isdigit():
                gpu_freq_mhz = round(int(f1) / 1e6, 1)
            pw = _read_text(hw / "power1_average") or _read_text(hw / "power1_input")
            if pw and pw.isdigit():
                apu_power_w = round(int(pw) / 1e6, 2)

    # Battery discharge rate (W) and capacity (%)
    bat_power_w: Optional[float] = None
    bat_pct: Optional[int] = None
    bat_status: Optional[str] = None
    for bat in sorted(sysfs_root.glob("class/power_supply/BAT*")):
        bat_status = _read_text(bat / "status")
        cap = _read_text(bat / "capacity")
        if cap and cap.isdigit():
            bat_pct = int(cap)
        pnow = _read_text(bat / "power_now")
        if pnow and pnow.lstrip("-").isdigit():
            bat_power_w = round(abs(int(pnow)) / 1e6, 2)
        else:
            cur = _read_text(bat / "current_now")
            volt = _read_text(bat / "voltage_now")
            if cur and volt and cur.lstrip("-").isdigit() and volt.isdigit():
                bat_power_w = round((abs(int(cur)) * int(volt)) / 1e12, 2)
        break

    # RAM used (MB)
    ram_used_mb: Optional[float] = None
    meminfo = _read_text(Path("/proc/meminfo"))
    if meminfo:
        kv: Dict[str, int] = {}
        for line in meminfo.splitlines():
            if ":" in line:
                k, rest = line.split(":", 1)
                tok = rest.strip().split()
                if tok and tok[0].isdigit():
                    kv[k] = int(tok[0])
        if "MemTotal" in kv and "MemAvailable" in kv:
            ram_used_mb = round((kv["MemTotal"] - kv["MemAvailable"]) / 1024.0, 1)

    return {
        "cpu_freq_avg_mhz": round(statistics.mean(cpu_freqs), 1) if cpu_freqs else None,
        "gpu_freq_mhz": gpu_freq_mhz,
        "apu_power_w": apu_power_w,
        "battery_discharge_w": bat_power_w,
        "battery_pct": bat_pct,
        "battery_status": bat_status,
        "ram_used_mb": ram_used_mb,
        "temperatures_c": temps_c,
    }


def parse_mangohud_csv(csv_path: Path) -> Dict[str, Optional[float]]:
    """Parse a MangoHud CSV log for average FPS, 1% low FPS, and p95/p99 frame times."""
    fps_vals: List[float] = []
    frametime_ms: List[float] = []
    with csv_path.open("r", encoding="utf-8", errors="replace") as fh:
        # MangoHud CSVs often contain metadata header lines before the column header
        lines = fh.readlines()
    header_idx = None
    for i, line in enumerate(lines):
        if "fps" in line.lower() and "frametime" in line.lower():
            header_idx = i
            break
    if header_idx is None:
        return {"avg_fps": None, "fps_1pct_low": None, "frametime_p95_ms": None, "frametime_p99_ms": None}

    reader = csv.DictReader(lines[header_idx:])
    for row in reader:
        lower = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        try:
            if lower.get("fps"):
                fps_vals.append(float(lower["fps"]))
            if lower.get("frametime"):
                frametime_ms.append(float(lower["frametime"]))
        except ValueError:
            continue

    def _percentile(vals: List[float], pct: float) -> Optional[float]:
        if not vals:
            return None
        s = sorted(vals)
        idx = min(len(s) - 1, max(0, int(round((pct / 100.0) * (len(s) - 1)))))
        return round(s[idx], 2)

    return {
        "avg_fps": round(statistics.mean(fps_vals), 2) if fps_vals else None,
        "fps_1pct_low": _percentile(fps_vals, 1.0),
        "frametime_p95_ms": _percentile(frametime_ms, 95.0),
        "frametime_p99_ms": _percentile(frametime_ms, 99.0),
    }


def collect_boot_time() -> Dict[str, Any]:
    """Read boot duration via systemd-analyze when present, or report unavailable."""
    try:
        res = subprocess.run(["systemd-analyze", "time"], capture_output=True, text=True, timeout=5, check=False)
        if res.returncode == 0 and res.stdout.strip():
            return {"source": "systemd-analyze", "raw": res.stdout.strip()}
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return {"source": "unavailable", "raw": None}


def detect_dmi_product() -> str:
    return _read_text(Path("/sys/class/dmi/id/product_name")) or "unknown"


def summarize_samples(samples: List[Dict[str, Any]], cpu_utils: List[float]) -> Dict[str, Any]:
    def _mean(key: str) -> Optional[float]:
        vals = [s[key] for s in samples if s.get(key) is not None]
        return round(statistics.mean(vals), 2) if vals else None

    temp_keys = sorted({k for s in samples for k in s.get("temperatures_c", {})})
    temps_avg = {
        k: round(
            statistics.mean([s["temperatures_c"][k] for s in samples if k in s.get("temperatures_c", {})]),
            2,
        )
        for k in temp_keys
    }

    return {
        "sample_count": len(samples),
        "cpu_freq_avg_mhz": _mean("cpu_freq_avg_mhz"),
        "gpu_freq_avg_mhz": _mean("gpu_freq_mhz"),
        "apu_power_avg_w": _mean("apu_power_w"),
        "battery_discharge_avg_w": _mean("battery_discharge_w"),
        "ram_used_avg_mb": _mean("ram_used_mb"),
        "cpu_utilization_avg_pct": round(statistics.mean(cpu_utils), 2) if cpu_utils else None,
        "temperatures_avg_c": temps_avg,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Win4too reproducible GPD Win 4 benchmarking suite.")
    parser.add_argument("--mode", choices=["idle", "workload", "boot", "suspend"], default="idle")
    parser.add_argument("--target", choices=COMPARISON_TARGETS, default="win4too-optimized")
    parser.add_argument("--tdp-w", type=int, choices=SUPPORTED_TDPS_W, default=15)
    parser.add_argument("--duration", type=int, default=60, help="Sampling duration in seconds")
    parser.add_argument("--interval", type=float, default=1.0, help="Sampling interval in seconds")
    parser.add_argument("--resolution", default="1920x1080")
    parser.add_argument("--refresh-hz", type=int, default=60)
    parser.add_argument("--brightness-pct", type=int, default=60)
    parser.add_argument("--workload-name", default="idle")
    parser.add_argument("--mangohud-csv", type=Path, default=None, help="Optional MangoHud CSV for FPS/frame-time stats")
    parser.add_argument("--output", type=Path, required=True, help="Output JSON report path")
    parser.add_argument("--dry-run", action="store_true", help="Schema/harness dry-run (marks verification_level=simulated)")
    args = parser.parse_args(argv)

    dmi_product = detect_dmi_product()
    is_gpd_win4 = "G1618-04" in dmi_product or "WIN 4" in dmi_product.upper()
    verification_level = "simulated" if args.dry_run else ("hardware_verified" if is_gpd_win4 else "unverified_host")

    samples: List[Dict[str, Any]] = []
    cpu_utils: List[float] = []

    if args.mode in {"idle", "workload"}:
        steps = 1 if args.dry_run else max(1, int(args.duration / max(args.interval, 0.2)))
        prev_idle, prev_total = read_cpu_stat()
        for i in range(steps):
            if i > 0 and not args.dry_run:
                time.sleep(args.interval)
            samples.append(sample_telemetry())
            cur_idle, cur_total = read_cpu_stat()
            d_total = cur_total - prev_total
            d_idle = cur_idle - prev_idle
            if d_total > 0:
                cpu_utils.append(round((1.0 - (d_idle / d_total)) * 100.0, 2))
            prev_idle, prev_total = cur_idle, cur_total

    fps_stats = parse_mangohud_csv(args.mangohud_csv) if args.mangohud_csv and args.mangohud_csv.is_file() else {
        "avg_fps": None,
        "fps_1pct_low": None,
        "frametime_p95_ms": None,
        "frametime_p99_ms": None,
    }

    report: Dict[str, Any] = {
        "schema_version": "1.0.0",
        "verification_level": verification_level,
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "comparison_target": args.target,
        "mode": args.mode,
        "environment": {
            "dmi_product": dmi_product,
            "kernel": platform.release(),
            "tdp_target_w": args.tdp_w,
            "resolution": args.resolution,
            "refresh_hz": args.refresh_hz,
            "brightness_pct": args.brightness_pct,
            "workload_name": args.workload_name,
        },
        "metrics": summarize_samples(samples, cpu_utils),
        "frame_pacing": fps_stats,
        "boot_time": collect_boot_time() if args.mode == "boot" else None,
        "suspend_resume": {
            "note": "Run `rtcwake -m mem -s 30` on physical GPD Win 4 to verify s0ix resume reliability.",
            "tested": False,
        }
        if args.mode == "suspend"
        else None,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
