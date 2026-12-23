# Win4too Recovery Guide

Win4too is engineered so an experimental kernel, power profile, or in-place upgrade can always be recovered cleanly without re-installing the OS.

## 1. Recovering from an Experimental Kernel Failure

1. Power on the GPD Win 4 and open the bootloader menu (GRUB / systemd-boot).
2. Select the preserved **Gentoo recovery kernel** (`sys-kernel/gentoo-kernel-bin` or `sys-kernel/gentoo-kernel`).
3. Once booted, remove or mask the faulty experimental kernel version:
   ```bash
   sudo emerge --unmerge =sys-kernel/cachyos-kernel-<bad-version>
   ```
4. Regenerate bootloader config and report the issue with `/var/log/dmesg` or `journalctl -b -1`.

## 2. Reverting Power Management Settings (`win4too-powerd`)

All sysfs writes performed by `win4too-powerd` are snapshotted before first modification:

```bash
# Restore all modified sysfs paths immediately
win4too-powerctl restore

# Or stop the service (automatically restores original values when restore_on_exit=true)
sudo rc-service win4too-powerd stop
# (systemd: sudo systemctl stop win4too-powerd)
```

To permanently disable `win4too-powerd` until investigated:

```bash
sudo rc-update del win4too-powerd default
```

## 3. Reverting Hardware / Sysctl Overrides

All Win4too hardware and VM overrides live in isolated drop-in files and can be removed independently:

```bash
sudo rm -f /etc/udev/rules.d/90-win4too-*.rules
sudo rm -f /etc/modprobe.d/win4too-gpd-win4.conf
sudo rm -f /etc/sysctl.d/90-win4too-handheld.conf
sudo udevadm control --reload-rules && sudo udevadm trigger
sudo sysctl --system
```

## 4. In-Place Upgrade Rollback Reference

Inspect recorded pre-upgrade snapshots:

```bash
./system/upgrade/win4too-upgrade.sh --rollback-info
```

Snapshots in `/var/lib/win4too/upgrades/<timestamp>/` contain `uname.txt`, `boot-listing.txt`, and `world-installed.txt` so exact package versions can be restored via Portage or cached `gpkg` binpkgs.
