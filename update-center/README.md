# Win4too Update Center (Recovery Placeholder & Integration Contract)

> **Important:** The original **GTK Update Center** is being recovered separately. Per project policy, this directory does **not** invent a replacement GUI. Once the original source is recovered, it should be restored here without breaking existing workflows.

## Integration Contract for In-Place System Upgrades

When the original GTK Update Center is restored, it can integrate directly with the foundation components added in this branch:

1. **Backend Upgrade Runner:**
   - Invoke [`system/upgrade/win4too-upgrade.sh`](../system/upgrade/win4too-upgrade.sh) with `--check`, `--apply`, or `--rollback-info`.
   - Supports machine-readable status output (`--json`) for progress reporting in the GTK UI.
2. **Portage Binary Packages (`gpkg`):**
   - Experimental kernel and system packages produced by [`.github/workflows/binpkg-build.yml`](../.github/workflows/binpkg-build.yml) can be consumed via `/etc/portage/binrepos.conf` (template in [`system/portage/binrepos.conf.example`](../system/portage/binrepos.conf.example)).
   - Packages are verified using Portage's standard manifest/SHA-256 and optional GPG signature checks before installation.
3. **Channel Safety:**
   - `stable` channel: Verified Gentoo recovery kernel (`sys-kernel/gentoo-kernel-bin` or `sys-kernel/gentoo-kernel`) + tested userland updates.
   - `experimental` channel: Opt-in CachyOS-derived Win 4 kernel builds (`sys-kernel/cachyos-kernel` + `win4too-kernel-config`). Untested kernels are **never** auto-promoted to `stable`.
4. **Recovery Kernel Preservation:**
   - Every in-place upgrade keeps the last known-good conventional Gentoo recovery kernel installed and selectable in the bootloader.

See [docs/IN_PLACE_UPGRADES.md](../docs/IN_PLACE_UPGRADES.md) for the complete in-place upgrade specification.
