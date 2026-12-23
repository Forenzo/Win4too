# Third-Party Notices and Upstream Attribution

Win4too integrates and evaluates upstream open-source projects as version-pinned external dependencies (see [pins.json](pins.json)). All upstream code, patches, ebuilds, and documentation remain the property of their respective authors and retain their original licenses.

| Project | Repository | License | Usage in Win4too |
| --- | --- | --- | --- |
| Gentoo Linux & Portage | https://www.gentoo.org/ | GPL-2.0 | Base OS, package manager, distribution kernel eclasses, recovery kernel |
| CachyOS-kernels (Gentoo overlay) | https://github.com/Szowisz/CachyOS-kernels | GPL-3.0 | Version-pinned Gentoo overlay providing `sys-kernel/cachyos-kernel` and `sys-kernel/cachyos-sources` |
| CachyOS Linux | https://github.com/CachyOS/linux | GPL-2.0-only | Pre-patched upstream kernel source tarballs for experimental builds |
| CachyOS linux-cachyos | https://github.com/CachyOS/linux-cachyos | GPL-2.0-only | Reference handheld/deckify kernel configuration and build flags |
| CachyOS kernel-patches | https://github.com/CachyOS/kernel-patches | GPL-2.0-only | Reference scheduler (BORE) and optimization patchsets |
| sched-ext (`scx`) | https://github.com/sched-ext/scx | GPL-2.0-only | Optional BPF userspace schedulers (`scx_lavd`, `scx_bpfland`) |
| RyzenAdj | https://github.com/FlyGoat/RyzenAdj | LGPL-3.0 | Optional AMD SMU TDP/PPT tuning backend |
| Handheld Daemon (HHD) | https://github.com/hhd-dev/hhd | GPL-3.0 | Evaluated reference for handheld input/gyro/TDP handling |
| InputPlumber | https://github.com/ShadowBlip/InputPlumber | GPL-3.0 | Evaluated Steam-independent input routing daemon |
| gpd-win-tricks | https://github.com/aarron-lee/gpd-win-tricks | MIT | Reference for GPD Win 4 suspend/resume and fingerprint sensor workarounds |
| pyWinControls | https://github.com/pelrun/pyWinControls | GPL-3.0 | Evaluated CLI tool for GPD Win 4 rear L4/R4 button programming |
| PowerControl | https://github.com/mengmeet/PowerControl | GPL-3.0 | Evaluated Decky plugin reference (not a Win4too dependency) |
