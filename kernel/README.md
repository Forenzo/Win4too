# Win4too Kernel Subsystem

Win4too maintains a **dual-kernel architecture** on Gentoo:

1. **Conventional Recovery Kernel (mandatory fallback):** `sys-kernel/gentoo-kernel-bin` (or `sys-kernel/gentoo-kernel`) configured with [`configs/win4-recovery.config`](configs/win4-recovery.config). Always preserved in `/boot` and never removed by experimental kernel updates.
2. **Experimental CachyOS-Derived Kernel:** `sys-kernel/cachyos-kernel` from the version-pinned [`Szowisz/CachyOS-kernels`](https://github.com/Szowisz/CachyOS-kernels) Gentoo overlay, layered with [`configs/win4-7640u-cachyos.config`](configs/win4-7640u-cachyos.config).

## Why Pin `Szowisz/CachyOS-kernels` Instead of Forking?

- `Szowisz/CachyOS-kernels` already tracks upstream `CachyOS/linux`, `CachyOS/linux-cachyos`, and `CachyOS/kernel-patches` using Gentoo's standard `kernel-build` distribution kernel eclass and pinned Manifest hashes.
- Because `kernel-build` automatically merges fragments from `/etc/kernel/config.d/*.config`, Win4too can ship its GPD Win 4 hardware and battery-efficiency overrides cleanly via `sys-kernel/win4too-kernel-config` in [`overlay/`](../overlay/) without maintaining a divergent fork of CachyOS ebuilds.

## Recommended Portage USE Flags (GPD Win 4 — Ryzen 5 7640U)

See [`system/portage/package.use/win4too-kernel`](../system/portage/package.use/win4too-kernel):

```text
sys-kernel/cachyos-kernel mzen4 clang llvm-lto-thin bore hz_ticks_300 tickrate_idle preempt_full hugepage_madvise -o3 -per-gov
```

For the detailed technical rationale behind each choice (Zen 4, ThinLTO, AutoFDO/Propeller, LAVD/`sched-ext`, AMD P-State EPP, 300 Hz vs 1000 Hz, NTSync, MGLRU, THP `madvise`, AMDGPU PM, and GPD drivers), see **[docs/KERNEL_EVALUATION.md](../docs/KERNEL_EVALUATION.md)**.

## Driver Validation

Every CI build and local config merge runs:

```bash
python3 kernel/scripts/validate-config.py \
  --config <path-to-.config> \
  --required kernel/configs/required-drivers.txt
```

This guarantees that critical GPD Win 4 drivers (AMD P-State, `amd_pmc`, AMDGPU DC, `gpd-fan`/hwmon, `xpad`, `hidraw`, IIO, AMD Phoenix audio, Intel AX210 Wi-Fi/BT, NVMe, ZRAM, `sched_ext`, NTSync) are never silently dropped by upstream config churn.
