# GPD Win 4 (Ryzen 5 7640U) Hardware Compatibility Audit & Integration

This document audits upstream Linux hardware support for the **GPD Win 4 (AMD Ryzen 5 7640U / Radeon 760M)** and defines Win4too's Steam-independent integration strategy.

> **Safety policy:** Win4too **never** performs undocumented raw embedded-controller (EC) port I/O writes. All fan, thermal, and power controls must go through mainline kernel drivers (`gpd-fan`, `amd_pstate`, `amdgpu`, `acpi_platform_profile`) or verified userspace SMU interfaces (`ryzenadj`) with conservative bounds and automatic fallback.

---

## 1. Upstream Project Evaluation

| Upstream Project | Capabilities | Steam / Decky Dependency | Win4too Verdict |
| --- | --- | --- | --- |
| **Native Linux Platform Drivers** (`amd_pstate`, `amd_pmc`, `amdgpu`, `gpd-fan`, `xpad`, `iio`, `snd_soc_amd_ps`) | CPU P-state/EPP, s0ix suspend, GPU DPM, GPD hwmon fan control (Linux 6.13+), X-Input controller, IIO gyro, Phoenix audio | **None** | **Primary foundation.** Prefer mainline kernel drivers over out-of-tree daemons whenever available. |
| **Handheld Daemon (`hhd-dev/hhd`)** | Controller emulation (DualSense/X-Input), gyro forwarding, TDP via `adjustor`, overlay integration | Optional (often paired with Steam/Gamescope, works standalone) | **Optional companion.** Useful reference for gyro/controller routing, but not mandatory for core Win4too hardware operation. |
| **InputPlumber (`ShadowBlip/InputPlumber`)** | Rust-based DBus input router/remapper (evdev/hidraw/IIO gyro -> virtual gamepad/KB/mouse) | **None** | **Recommended optional input router** for remapping rear buttons and gyro in the PSP-inspired shell without Steam Input. |
| **GPD Win Linux Tricks (`aarron-lee/gpd-win-tricks`)** | Documented workarounds for Win 4 fingerprint sensor suspend bugs, gyro ACPI quirks, BIOS notes | None (some guides target Bazzite/SteamOS) | **Adopt verified udev/suspend fixes** (e.g. disabling unusable fingerprint sensor USB wakeup). |
| **pyWinControls (`pelrun/pyWinControls`)** | Reverse-engineered USB HID CLI to program GPD Win 4 rear L4/R4 macro buttons and deadzones | **None** | **Recommended tool** for configuring rear L4/R4 buttons natively from Win4too without Windows or Steam. |
| **PowerControl (`mengmeet/PowerControl`)** | TDP, GPU clock, and fan curve UI | **Requires Decky Loader + Steam** | **Do not adopt as dependency.** Inspires feature parity, but Win4too implements standalone `win4too-powerd` instead. |

---

## 2. GPD Win 4 Hardware Subsystem Matrix

| Subsystem | Expected Hardware (7640U) | Linux Driver / Interface | Status & Verification Level | Win4too Integration Plan |
| --- | --- | --- | --- | --- |
| **TDP Control** | AMD Phoenix SMU (7640U) | `amd_pstate` + `platform_profile` + optional `ryzenadj` (`stapm-limit`, `fast-limit`, `slow-limit`) | **Design / Requires on-device validation** | Managed by `win4too-powerd` across 4 experimental profiles (Retro 4–6 W, Portable 7–10 W, Balanced 12–15 W, Performance 20–28 W). Never writes raw EC registers. |
| **Fan Control** | GPD EC fan controller | Mainline `gpd-fan` (`CONFIG_SENSORS_GPD=m`, Linux 6.13+) exposing standard `hwmon` `fan1_input` / `pwm1` / `pwm1_enable` | **Mainline driver enabled; requires 7640U DMI verification** | Read-only monitoring by default; PWM control only enabled when `gpd-fan` binds cleanly via verified DMI table. Falls back to BIOS/EC automatic curve (`pwm1_enable=2`). |
| **Rear Programmable Buttons (L4 / R4)** | Internal USB HID controller MCU | `hidraw` + `pyWinControls` (persistent hardware mapping) + optional `InputPlumber` | **Supported via HID; requires on-device VID/PID check** | `90-win4too-input.rules` grants `input` group access to GPD HID devices so the shell/CLI can bind L4/R4 to shell overlay / quick-menu keys without Steam. |
| **Controller & Mouse Modes** | Physical side slide switch | Hardware toggles USB device between X-Input (`xpad`) and HID mouse/keyboard (`usbhid`) | **Native kernel support** | Works out of the box with `CONFIG_JOYSTICK_XPAD=m` and `CONFIG_USB_HID=y`; no Steam Input required. |
| **Gyroscope / IMU** | Bosch BMI260 / BMI160 (ACPI table quirk on older BIOS) | Linux `iio` (`bmi160_i2c` / `bmi323_i2c` or `bmi260` where applicable) | **Known BIOS/ACPI quirk; requires on-device probe** | `hw-probe.sh` detects IIO device and ACPI ID (`BMI0160:00` vs `BOSC0260`). `90-win4too-input.rules` exposes `/dev/iio:device*` to `input` group for `InputPlumber` or shell consumers. |
| **Display Orientation & Refresh** | 6" 1920 × 1080 internal panel | `amdgpu` + `CONFIG_DRM_PANEL_ORIENTATION_QUIRKS=y` | **Native kernel + Wayland/KMS** | Kernel panel orientation quirks handle portrait-mounted panels automatically; refresh-rate switching (60 Hz / 40 Hz where supported by EDID) exposed via Wayland/DRM. |
| **Audio** | AMD Phoenix ACP + Realtek HDA | `snd_soc_amd_ps`, `snd_soc_amd_acp6x`, `snd_hda_codec_realtek` + PipeWire/WirePlumber | **Native kernel support** | Enabled in both experimental and recovery kernels; PipeWire recommended for low-latency audio without PulseAudio bloat. |
| **Suspend & Resume** | AMD Phoenix s0ix (`s2idle`) | `amd_pmc` + udev wakeup disable for unsupported fingerprint sensor | **Known flaky wakeup if FP sensor active** | `90-win4too-suspend.rules` disables USB wakeup/power for the unsupported GPD Win 4 fingerprint sensor (`2808:*` / FocalTech) to prevent spurious wakes. |
| **Battery Reporting** | 45.62 Wh Li-Po smart battery | ACPI `battery` (`/sys/class/power_supply/BAT0`) | **Native kernel support** | `win4too-powerd` and `testing/benchmarks/win4-bench.py` read `power_now` (or `current_now * voltage_now`), `energy_now`, `capacity`, and `status`. |

---

## 3. Installed Hardware Configuration Files

- [`udev/90-win4too-suspend.rules`](udev/90-win4too-suspend.rules): Disables USB wakeup on the unsupported GPD Win 4 fingerprint sensor to improve s0ix suspend reliability.
- [`udev/90-win4too-input.rules`](udev/90-win4too-input.rules): Grants `input` group permissions for `iio` gyroscope devices and `hidraw` gamepad interfaces without requiring Steam or root.
- [`modprobe.d/win4too-gpd-win4.conf`](modprobe.d/win4too-gpd-win4.conf): Safe module defaults for `amdgpu` power management and `gpd-fan` (`gpd_fan`).
- [`scripts/hw-probe.sh`](scripts/hw-probe.sh): Read-only diagnostic script to run directly on a GPD Win 4 to collect DMI strings, BIOS version, `amd_pstate` mode, `amd_pmc` status, hwmon sensors, IIO gyro nodes, battery sysfs, and USB VID/PIDs.
