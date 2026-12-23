# Win4too Battery Efficiency Subsystem (`win4too-powerd`)

`win4too-powerd` is a standalone, zero-external-dependency Python 3 power management service designed for the **GPD Win 4 (Ryzen 5 7640U / 45.62 Wh battery)**. It communicates with the PSP-inspired graphical shell and `win4too-powerctl` CLI over a local Unix domain socket (`/run/win4too-powerd.sock`) without requiring Steam, Decky Loader, or heavy desktop daemons.

## Experimental Power Profiles

> **Notice:** These APU power ranges are **experimental targets**, not validated hardware limits. All settings are snapshotted before modification and can be reverted at any time (`win4too-powerctl restore` or daemon shutdown).

| Profile | APU Power Target | CPU Boost | AMD P-State EPP | GPU DPM | PCIe ASPM | Target Workload |
| --- | --- | --- | --- | --- | --- | --- |
| **Retro** | 4–6 W (5 W default) | Off | `power` | `low` | `powersupersave` | 2D indies, PSP/PS1/GBA/SNES emulation |
| **Portable** | 7–10 W (8 W default) | Off | `balance_power` | `auto` | `powersave` | Lighter 3D titles, PS2/GC/Wii emulation |
| **Balanced** | 12–15 W (15 W default) | On | `balance_performance` | `auto` | `default` | Default handheld gaming sweet spot |
| **Performance** | 20–28 W (25 W default, 28 W max) | On | `performance` | `auto` | `default` | Demanding 3D titles (best on AC) |

## Battery Efficiency Areas Investigated

1. **Dynamic CPU Frequency & Boost Control:** Disabling turbo boost in Retro/Portable eliminates high-voltage frequency spikes on Zen 4 that burn watts for minimal frame-time gain in GPU- or frame-capped workloads.
2. **AMD P-State & EPP:** Uses `amd_pstate=active` (`CONFIG_X86_AMD_PSTATE_DEFAULT_MODE=3`) to let the hardware SMU scale frequency smoothly per EPP hint (`power` -> `performance`).
3. **GPU Frequency Management:** Uses AMDGPU `power_dpm_force_performance_level` (`low` for Retro, `auto` for Portable/Balanced/Performance) so the Radeon 760M stays in low-voltage DPM states when idle or lightly loaded.
4. **Workload-Aware Scheduler Selection:** Kernel enables `CONFIG_SCHED_CLASS_EXT=y` so `scx_lavd` (`--powersave`, `--autopower`, `--performance`) can be evaluated alongside built-in EEVDF/BORE.
5. **Display Refresh Rate & Brightness:** Profile metadata exposes target refresh rate (60 Hz / optional 40 Hz EDID mode) and brightness hints to the PSP-inspired shell.
6. **PCIe ASPM:** Scales between `powersupersave`, `powersave`, and `default` via `/sys/module/pcie_aspm/parameters/policy` when permitted by kernel/BIOS.
7. **NVMe Power States:** Relies on APST (`nvme_core.default_ps_max_latency_us`) and kernel defaults; tuned carefully to avoid resume timeouts on OEM NVMe drives.
8. **USB Runtime Power Management:** Handled selectively via `hardware/udev/90-win4too-suspend.rules` (notably suspending the unsupported fingerprint reader) without breaking active gamepads.
9. **Wi-Fi Power Saving:** Enabled via `iwlwifi`/`iwlmvm` defaults in `hardware/modprobe.d/win4too-gpd-win4.conf` and toggleable per profile.
10. **ZRAM:** Configured in `system/zram/zram-generator.conf` using `zstd` compression to protect 16 GB shared RAM/VRAM from disk swap thrashing.
11. **Background Service Reduction:** Gentoo minimal service footprint (no unnecessary desktop indexers, Bluetooth/CUPS/Avahi optional, no mandatory Steam background client).
12. **Launcher Resource Consumption:** `set_game_mode` IPC hook notifies the PSP-inspired shell to pause animations and release GPU textures while games are running.

## Quick Usage

```bash
# Dry-run on any Linux host without touching sysfs
PYTHONPATH=power python3 -m win4too_powerd.cli --dry-run list-profiles
PYTHONPATH=power python3 -m win4too_powerd.cli --dry-run set-profile portable

# Start daemon on GPD Win 4 (OpenRC)
rc-service win4too-powerd start
win4too-powerctl status
win4too-powerctl set-profile retro
win4too-powerctl restore
```
