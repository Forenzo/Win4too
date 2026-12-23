# Win4too System Configuration

This directory contains Gentoo system configuration templates and the in-place system upgrade runner for the GPD Win 4:

- [`portage/repos.conf/`](portage/repos.conf/): Portage repository definitions for `win4too` and the version-pinned `CachyOS-kernels` overlay.
- [`portage/make.conf.win4-7640u`](portage/make.conf.win4-7640u): Zen 4 (`-march=znver4 -O2`) `make.conf` template with `gpkg` binary package support.
- [`portage/package.use/win4too-kernel`](portage/package.use/win4too-kernel): Battery-aware USE flags for `sys-kernel/cachyos-kernel` and `sys-kernel/win4too-kernel-config`.
- [`portage/binrepos.conf.example`](portage/binrepos.conf.example): Stable and opt-in experimental Portage binhost configuration.
- [`sysctl.d/90-win4too-handheld.conf`](sysctl.d/90-win4too-handheld.conf): ZRAM, MGLRU/VM, NVMe writeback, and NMI watchdog power tuning.
- [`zram/zram-generator.conf`](zram/zram-generator.conf): `zstd` ZRAM setup for 16 GB shared RAM/VRAM.
- [`upgrade/`](upgrade/): Safe in-place system upgrade runner and specification.
