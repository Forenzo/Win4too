# Win4too Installation Guide (Foundation Branch)

> **Missing Component Notice:** The original Win4too **Gentoo ISO build kit** and **GTK Update Center** are being recovered separately. This guide documents how to deploy the `develop/foundation` components on an existing Gentoo Linux installation on a GPD Win 4 (Ryzen 5 7640U) until the ISO kit is restored.

## 1. Configure Portage Overlays (Pinned Upstream)

```bash
# Install repo definitions
sudo cp system/portage/repos.conf/cachyos-kernels.conf /etc/portage/repos.conf/
sudo cp system/portage/repos.conf/win4too.conf /etc/portage/repos.conf/

# Sync overlays
sudo emaint sync -r CachyOS-kernels
sudo emaint sync -r win4too

# Pin CachyOS-kernels to the verified commit in upstream/pins.json
PIN_SHA="$(python3 -c 'import json; print(json.load(open("upstream/pins.json"))["dependencies"]["cachyos-kernels-overlay"]["commit"])')"
sudo git -C /var/db/repos/CachyOS-kernels checkout --detach "${PIN_SHA}"
```

## 2. Configure `make.conf` and Kernel USE Flags

Review [`system/portage/make.conf.win4-7640u`](../system/portage/make.conf.win4-7640u) and merge appropriate flags (`-march=znver4 -O2`, `VIDEO_CARDS="amdgpu radeonsi"`, `BINPKG_FORMAT="gpkg"`) into `/etc/portage/make.conf`.

Install the kernel USE flags:

```bash
sudo mkdir -p /etc/portage/package.use
sudo cp system/portage/package.use/win4too-kernel /etc/portage/package.use/
```

## 3. Install Dual Kernels (Recovery + Experimental)

Always install the conventional Gentoo recovery kernel **first** so you have a guaranteed bootable fallback:

```bash
# 1. Install Win4too kernel config fragments
sudo emerge --ask sys-kernel/win4too-kernel-config

# 2. Conventional recovery kernel (mandatory fallback)
sudo emerge --ask sys-kernel/gentoo-kernel-bin

# 3. Experimental CachyOS-derived Win 4 kernel (opt-in)
sudo emerge --ask sys-kernel/cachyos-kernel
```

Update your bootloader (GRUB or systemd-boot) and verify **both** the Gentoo recovery kernel and the `cachyos-kernel` entries are listed.

## 4. Install Hardware Rules, Sysctl, ZRAM, and `win4too-powerd`

```bash
sudo cp hardware/udev/90-win4too-*.rules /etc/udev/rules.d/
sudo cp hardware/modprobe.d/win4too-gpd-win4.conf /etc/modprobe.d/
sudo cp system/sysctl.d/90-win4too-handheld.conf /etc/sysctl.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
sudo sysctl --system

# Install and enable win4too-powerd
sudo emerge --ask sys-power/win4too-powerd
# OpenRC:
sudo rc-update add win4too-powerd default
sudo rc-service win4too-powerd start
# (Or systemd: sudo systemctl enable --now win4too-powerd)
```

## 5. Verify Hardware Capabilities (Read-Only)

```bash
./hardware/scripts/hw-probe.sh
win4too-powerctl status
```
