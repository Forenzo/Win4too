# Local Kernel Patches Policy

Win4too avoids carrying out-of-tree kernel patches whenever upstream Linux or the pinned `Szowisz/CachyOS-kernels` / `CachyOS/kernel-patches` repositories already provide the required fix.

When a GPD Win 4-specific patch is strictly required:
1. Place the patch in this directory as `NNNN-short-description.patch` with an upstream link or bug reference in the header.
2. Install it via `/etc/portage/patches/sys-kernel/cachyos-kernel/` (for Portage builds) and apply it in `kernel/scripts/build-kernel.sh` (for CI builds).
3. Drop the patch as soon as the fix lands in the pinned upstream kernel series.
