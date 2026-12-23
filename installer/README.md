# Win4too Installer & Gentoo ISO Build Kit (Recovery Placeholder)

> **Important:** The original **Gentoo ISO build kit** and installation scripts are being recovered separately. Per project policy, this directory does **not** fabricate a replacement ISO builder.

## Planned Integration Once Recovered

When the original ISO build kit is restored into this directory, it should wire in the following foundation assets:

1. **Dual-Kernel Boot Layout:**
   - Primary (opt-in experimental): `sys-kernel/cachyos-kernel` built with `kernel/configs/win4-7640u-cachyos.config`.
   - Recovery (mandatory default fallback): `sys-kernel/gentoo-kernel-bin` (or `gentoo-kernel`) with `kernel/configs/win4-recovery.config`.
   - Both kernels must appear as distinct entries in GRUB / systemd-boot so users can always fall back to the conventional Gentoo kernel after an experimental kernel update.
2. **Portage Configuration & Overlays:**
   - Install `system/portage/repos.conf/cachyos-kernels.conf` (pinned to `upstream/pins.json`) and `system/portage/repos.conf/win4too.conf`.
   - Install `system/portage/package.use/win4too-kernel` and base `system/portage/make.conf.win4-7640u`.
3. **Hardware & Power Defaults:**
   - Install `hardware/udev/*.rules`, `hardware/modprobe.d/win4too-gpd-win4.conf`, `system/sysctl.d/90-win4too-handheld.conf`, and `system/zram/zram-generator.conf`.
   - Enable `win4too-powerd` (OpenRC or systemd unit from `power/`).

See [docs/INSTALLATION.md](../docs/INSTALLATION.md) and [docs/RECOVERY.md](../docs/RECOVERY.md) for manual installation and recovery procedures on Gentoo.
