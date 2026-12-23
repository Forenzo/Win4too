# Win4too Gentoo Portage Overlay (`win4too`)

This overlay provides Win4too-specific packages and configuration ebuilds that layer cleanly on top of standard Gentoo (`gentoo`) and the version-pinned `CachyOS-kernels` overlay (`Szowisz/CachyOS-kernels`).

## Packages

- `sys-kernel/win4too-kernel-config`: Installs GPD Win 4 (7640U) kernel configuration fragments into `/etc/kernel/config.d/` for automatic merging by Gentoo's `kernel-build` eclass (`sys-kernel/cachyos-kernel` and `sys-kernel/gentoo-kernel`).
- `sys-power/win4too-powerd`: Installs the standalone `win4too-powerd` battery efficiency service, `win4too-powerctl` CLI, profile configs, and OpenRC/systemd units.

## Enabling Both Overlays

Copy [`system/portage/repos.conf/cachyos-kernels.conf`](../system/portage/repos.conf/cachyos-kernels.conf) and [`system/portage/repos.conf/win4too.conf`](../system/portage/repos.conf/win4too.conf) into `/etc/portage/repos.conf/`, then sync:

```bash
emaint sync -r CachyOS-kernels
emaint sync -r win4too
```

To stay on the exact commit pinned in [`upstream/pins.json`](../upstream/pins.json), check out that commit inside `/var/db/repos/CachyOS-kernels` and set `auto-sync = no` until the next tested pin bump.
