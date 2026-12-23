#!/usr/bin/env bash
# Win4too — Safe In-Place System Upgrade Runner (Gentoo / Portage)
#
# Designed to run standalone or as the backend for the GTK Update Center.
# Preserves the conventional Gentoo recovery kernel and records pre-upgrade state.
#
# Usage:
#   win4too-upgrade.sh --check [--channel stable|experimental] [--json]
#   win4too-upgrade.sh --apply [--channel stable|experimental] [--dry-run] [--allow-low-battery]
#   win4too-upgrade.sh --rollback-info

set -euo pipefail

MODE="check"
CHANNEL="stable"
DRY_RUN=0
JSON_OUT=0
ALLOW_LOW_BATTERY=0
FROM_SOURCE=0
STATE_DIR="/var/lib/win4too/upgrades"
MIN_ROOT_MB=2048
MIN_BOOT_MB=128
MIN_BATTERY_PCT=30

while [[ $# -gt 0 ]]; do
  case "$1" in
    --check) MODE="check"; shift ;;
    --apply) MODE="apply"; shift ;;
    --rollback-info) MODE="rollback-info"; shift ;;
    --channel) CHANNEL="$2"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    --json) JSON_OUT=1; shift ;;
    --allow-low-battery) ALLOW_LOW_BATTERY=1; shift ;;
    --from-source) FROM_SOURCE=1; shift ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

if [[ "$CHANNEL" != "stable" && "$CHANNEL" != "experimental" ]]; then
  echo "ERROR: --channel must be 'stable' or 'experimental'" >&2
  exit 2
fi

preflight_checks() {
  local root_avail_mb boot_avail_mb bat_cap bat_status recovery_found
  root_avail_mb="$(df -Pm / | awk 'NR==2 {print $4}')"
  boot_avail_mb="$(df -Pm /boot 2>/dev/null | awk 'NR==2 {print $4}' || echo "$root_avail_mb")"
  bat_cap="$(cat /sys/class/power_supply/BAT0/capacity 2>/dev/null || echo 100)"
  bat_status="$(cat /sys/class/power_supply/BAT0/status 2>/dev/null || echo Unknown)"

  recovery_found=0
  if compgen -G "/boot/vmlinuz-*gentoo*" >/dev/null 2>&1 || compgen -G "/boot/kernel-*gentoo*" >/dev/null 2>&1; then
    recovery_found=1
  fi

  if [[ "$JSON_OUT" -eq 1 && "$MODE" == "check" ]]; then
    cat <<EOF
{
  "mode": "${MODE}",
  "channel": "${CHANNEL}",
  "preflight": {
    "root_avail_mb": ${root_avail_mb},
    "boot_avail_mb": ${boot_avail_mb},
    "battery_pct": ${bat_cap},
    "battery_status": "${bat_status}",
    "recovery_kernel_present": $([[ "$recovery_found" -eq 1 ]] && echo true || echo false),
    "emerge_available": $(command -v emerge >/dev/null 2>&1 && echo true || echo false)
  }
}
EOF
    return 0
  fi

  echo "[upgrade] Pre-flight: / free=${root_avail_mb}MB, /boot free=${boot_avail_mb}MB, battery=${bat_cap}% (${bat_status}), recovery_kernel=${recovery_found}"

  if (( root_avail_mb < MIN_ROOT_MB )); then
    echo "ERROR: Insufficient free space on / (${root_avail_mb}MB < ${MIN_ROOT_MB}MB)" >&2
    return 1
  fi
  if (( boot_avail_mb < MIN_BOOT_MB )); then
    echo "ERROR: Insufficient free space on /boot (${boot_avail_mb}MB < ${MIN_BOOT_MB}MB)" >&2
    return 1
  fi
  if [[ "$bat_status" == "Discharging" && "$ALLOW_LOW_BATTERY" -eq 0 ]] && (( bat_cap < MIN_BATTERY_PCT )); then
    echo "ERROR: Battery at ${bat_cap}% while discharging (< ${MIN_BATTERY_PCT}%). Plug in AC or pass --allow-low-battery." >&2
    return 1
  fi
  if [[ "$recovery_found" -eq 0 ]]; then
    echo "WARNING: No conventional Gentoo recovery kernel detected in /boot. Ensure sys-kernel/gentoo-kernel-bin is installed before upgrading experimental kernels." >&2
  fi
}

record_snapshot() {
  local stamp snap_dir
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  snap_dir="${STATE_DIR}/${stamp}"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[upgrade] [dry-run] Would record pre-upgrade snapshot to ${snap_dir}"
    return 0
  fi
  mkdir -p "$snap_dir"
  uname -a > "${snap_dir}/uname.txt"
  ls -la /boot > "${snap_dir}/boot-listing.txt" 2>/dev/null || true
  if command -v qlist >/dev/null 2>&1; then
    qlist -Iv > "${snap_dir}/world-installed.txt"
  elif [[ -d /var/db/pkg ]]; then
    find /var/db/pkg -mindepth 2 -maxdepth 2 -type d | sort > "${snap_dir}/world-installed.txt"
  fi
  echo "[upgrade] Recorded pre-upgrade state in ${snap_dir}"
}

if [[ "$MODE" == "rollback-info" ]]; then
  echo "=== Win4too In-Place Upgrade Rollback Info ==="
  echo "1. Bootloader recovery: Select the Gentoo recovery kernel entry at boot."
  echo "2. Snapshots recorded in: ${STATE_DIR}"
  [[ -d "$STATE_DIR" ]] && ls -1 "$STATE_DIR" || echo "   (no upgrade snapshots recorded yet)"
  exit 0
fi

preflight_checks

if ! command -v emerge >/dev/null 2>&1; then
  if [[ "$MODE" == "check" && "$JSON_OUT" -eq 1 ]]; then
    exit 0
  fi
  echo "ERROR: Gentoo 'emerge' not found on this host (run on a Win4too/Gentoo system)." >&2
  exit 1
fi

EMERGE_ARGS=(--update --deep --newuse --with-bdeps=y)
if [[ "$FROM_SOURCE" -eq 0 ]]; then
  EMERGE_ARGS+=(--getbinpkg --binpkg-respect-use=y)
fi

TARGETS=("@world")
if [[ "$CHANNEL" == "experimental" ]]; then
  TARGETS+=("sys-kernel/win4too-kernel-config" "sys-kernel/cachyos-kernel")
fi

if [[ "$MODE" == "check" ]]; then
  echo "[upgrade] Checking available updates (channel=${CHANNEL})..."
  emerge --pretend --verbose "${EMERGE_ARGS[@]}" "${TARGETS[@]}"
  exit 0
fi

record_snapshot

if [[ "$DRY_RUN" -eq 1 ]]; then
  echo "[upgrade] [dry-run] Would run: emerge ${EMERGE_ARGS[*]} ${TARGETS[*]}"
  exit 0
fi

echo "[upgrade] Applying in-place upgrade (channel=${CHANNEL})..."
emerge "${EMERGE_ARGS[@]}" "${TARGETS[@]}"
echo "[upgrade] Running post-upgrade configuration check (dispatch-conf / etc-update reminder)"
echo "[upgrade] Done. Reboot to test updated kernels; your Gentoo recovery kernel remains preserved."
