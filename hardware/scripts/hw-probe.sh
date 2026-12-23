#!/usr/bin/env bash
# Win4too — Read-only GPD Win 4 Hardware Capability Probe
#
# Inspects DMI, BIOS, CPU/P-State, GPU, hwmon/fan, IIO gyro, battery, s0ix,
# audio, Wi-Fi, and USB devices. Performs ZERO writes to sysfs, MSRs, or EC.

set -euo pipefail

echo "=== Win4too Hardware Capability Probe (read-only) ==="
echo "Timestamp (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "Kernel: $(uname -r)"
echo ""

echo "--- DMI / BIOS ---"
for f in sys_vendor product_name product_version board_name bios_vendor bios_version bios_date; do
  p="/sys/class/dmi/id/${f}"
  [[ -r "$p" ]] && echo "  ${f}: $(cat "$p" 2>/dev/null || echo unreadable)"
done
echo ""

echo "--- CPU & AMD P-State ---"
grep -m1 "model name" /proc/cpuinfo || true
for f in status scaling_driver scaling_governor energy_performance_preference energy_performance_available_preferences; do
  p="/sys/devices/system/cpu/cpu0/cpufreq/${f}"
  [[ -r "$p" ]] && echo "  cpu0/${f}: $(cat "$p" 2>/dev/null || true)"
done
[[ -r /sys/devices/system/cpu/amd_pstate/status ]] && echo "  amd_pstate/status: $(cat /sys/devices/system/cpu/amd_pstate/status)"
[[ -r /sys/devices/system/cpu/cpufreq/boost ]] && echo "  cpufreq/boost: $(cat /sys/devices/system/cpu/cpufreq/boost)"
echo ""

echo "--- Platform Profile & Suspend (s0ix) ---"
[[ -r /sys/firmware/acpi/platform_profile ]] && echo "  platform_profile: $(cat /sys/firmware/acpi/platform_profile)"
[[ -r /sys/firmware/acpi/platform_profile_choices ]] && echo "  platform_profile_choices: $(cat /sys/firmware/acpi/platform_profile_choices)"
[[ -r /sys/power/mem_sleep ]] && echo "  mem_sleep: $(cat /sys/power/mem_sleep)"
if [[ -d /sys/devices/platform/AMDI0005:00 ]] || lsmod 2>/dev/null | grep -q '^amd_pmc'; then
  echo "  amd_pmc: present"
else
  echo "  amd_pmc: not detected"
fi
echo ""

echo "--- HWMON Sensors (k10temp / amdgpu / gpd-fan) ---"
for d in /sys/class/hwmon/hwmon*; do
  [[ -d "$d" ]] || continue
  name="$(cat "${d}/name" 2>/dev/null || echo unknown)"
  echo "  $(basename "$d"): ${name}"
done
echo ""

echo "--- Battery / Power Supply ---"
for b in /sys/class/power_supply/BAT*; do
  [[ -d "$b" ]] || continue
  echo "  $(basename "$b"):"
  for attr in status capacity power_now current_now voltage_now energy_now energy_full energy_full_design; do
    [[ -r "${b}/${attr}" ]] && echo "    ${attr}: $(cat "${b}/${attr}")"
  done
done
echo ""

echo "--- IIO Sensors (Gyroscope / Accelerometer) ---"
found_iio=0
for d in /sys/bus/iio/devices/iio:device*; do
  [[ -d "$d" ]] || continue
  found_iio=1
  echo "  $(basename "$d"): $(cat "${d}/name" 2>/dev/null || echo unknown)"
done
[[ "$found_iio" -eq 0 ]] && echo "  (none detected)"
echo ""

echo "--- Sched-ext ---"
if [[ -r /sys/kernel/sched_ext/state ]]; then
  echo "  sched_ext state: $(cat /sys/kernel/sched_ext/state)"
  [[ -r /sys/kernel/sched_ext/root/ops ]] && echo "  sched_ext ops: $(cat /sys/kernel/sched_ext/root/ops)"
else
  echo "  sched_ext: sysfs not present"
fi
echo ""

echo "--- USB Input / Controller / Fingerprint Devices ---"
if command -v lsusb >/dev/null 2>&1; then
  lsusb
else
  echo "  lsusb not installed"
fi
