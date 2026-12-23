# Win4too In-Place System Upgrades

Win4too is a rolling Gentoo-based handheld OS that supports **safe, in-place system upgrades** without requiring users to re-flash an ISO image or compile multi-hour packages on a 45.62 Wh battery.

## Architecture Overview

1. **Portage Binary Packages (`gpkg`):**
   - Win4too builds Portage-native `gpkg` binary packages via [`.github/workflows/binpkg-build.yml`](../.github/workflows/binpkg-build.yml) targeting `amd64` / `znver4`.
   - Devices consume signed binary packages via `/etc/portage/binrepos.conf` (template in [`system/portage/binrepos.conf.example`](../system/portage/binrepos.conf.example)) with `FEATURES="getbinpkg binpkg-request-signature"`.
   - Users can still fall back to source compilation (`--from-source`) at any time—preserving full Gentoo flexibility.

2. **Two Isolated Channels:**
   - **`stable` (default):** Verified Gentoo userland updates, `win4too-powerd`, and the conventional Gentoo recovery kernel.
   - **`experimental` (opt-in):** Experimental CachyOS-derived GPD Win 4 kernel builds (`sys-kernel/cachyos-kernel` + `sys-kernel/win4too-kernel-config`). **Untested kernels are never automatically promoted to `stable`.**

3. **Transactional-Style Pre-Flight & Recovery Preservation:**
   - [`system/upgrade/win4too-upgrade.sh`](../system/upgrade/win4too-upgrade.sh) enforces:
     - Minimum free disk space on `/` (2 GB) and `/boot` (128 MB).
     - Minimum battery charge (30% when discharging, unless AC connected or `--allow-low-battery`).
     - Verification that a conventional Gentoo recovery kernel exists in `/boot`.
     - Pre-upgrade snapshot of installed package atoms and `/boot` listing under `/var/lib/win4too/upgrades/<timestamp>/`.
     - Strict preservation of the recovery kernel slot during experimental kernel updates.

4. **Integration with the Original GTK Update Center:**
   - Once the original GTK Update Center is recovered into [`update-center/`](../update-center/), it can call:
     - `win4too-upgrade.sh --check --json` for pre-flight status and update discovery.
     - `win4too-upgrade.sh --apply --channel stable` (or `experimental` when opted in by the user).
     - `win4too-upgrade.sh --rollback-info` to display recorded upgrade snapshots and bootloader recovery instructions.

## Running an In-Place Upgrade from CLI

```bash
# Check available updates (stable channel)
sudo ./system/upgrade/win4too-upgrade.sh --check

# Dry-run an upgrade before applying
sudo ./system/upgrade/win4too-upgrade.sh --apply --dry-run

# Apply stable in-place upgrade (prefers Portage gpkg binpkgs)
sudo ./system/upgrade/win4too-upgrade.sh --apply --channel stable

# Opt-in to experimental Win 4 CachyOS kernel upgrade
sudo ./system/upgrade/win4too-upgrade.sh --apply --channel experimental
```

## Rollback Strategy

- **Bootloader fallback:** Reboot and select the preserved Gentoo recovery kernel entry.
- **Configuration rollback:** Restore original sysfs/power state with `win4too-powerctl restore`.
- **Package history:** Inspect `/var/lib/win4too/upgrades/<timestamp>/world-installed.txt` and Portage's `/var/log/emerge.log` to downgrade any specific atom if needed.
