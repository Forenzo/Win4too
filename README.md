# Win4too

**Win4too** is an independent, lightweight, console-first Gentoo Linux distribution designed specifically for the **GPD Win 4** handheld PC, featuring a PSP-inspired graphical shell.

> **Branch notice:** This work lives on `develop/foundation`. The upstream `Forenzo/Win4too` repository was empty at the time this branch was created; the original Gentoo ISO build kit and GTK Update Center are being recovered separately and are intentionally not replaced here.

## Primary Target Hardware

| Component | Specification |
| --- | --- |
| APU | AMD Ryzen 5 7640U (Zen 4, 6C/12T) |
| GPU | AMD Radeon 760M (RDNA 3, 8 CU) |
| Memory | 16 GB LPDDR5x shared RAM |
| Battery | 45.62 Wh |
| Display | 6" 1920 × 1080 internal display |

## Design Principles

- **Gentoo foundation:** Portage, USE flags, and clean source/binpkg workflows remain the core OS.
- **CachyOS as an upstream optimization source:** Pinned via `Szowisz/CachyOS-kernels` and upstream CachyOS kernel sources rather than replacing Gentoo.
- **PSP-inspired console shell:** Lightweight, console-first interface; **Steam is strictly optional** and never required for hardware control.
- **Performance per watt first:** Every kernel, scheduler, and power optimization is evaluated for battery efficiency on a 45.62 Wh handheld.
- **Safe recovery and in-place upgrades:** A conventional Gentoo recovery kernel is always preserved alongside the experimental CachyOS-derived kernel, and in-place upgrades preserve bootable fallback entries.

## Repository Structure

```text
Win4too/
├── .github/workflows/   # CI validation, automated experimental kernel builds, Gentoo binpkg builds
├── docs/                # Installation, in-place upgrades, kernel evaluation, testing, and recovery guides
├── hardware/            # GPD Win 4 hardware compatibility audit, udev/modprobe rules, read-only probe
├── installer/           # Integration point for the original Gentoo ISO build kit (being recovered)
├── kernel/              # CachyOS kernel integration, Win 4 & recovery config fragments, driver validator
├── overlay/             # Win4too Gentoo Portage overlay (win4too)
├── power/               # Standalone battery efficiency daemon (win4too-powerd) + CLI + IPC
├── shell/               # PSP-inspired console shell integration contracts (powerd & Update Center IPC)
├── system/              # Portage configs, sysctl/ZRAM tuning, and in-place system upgrade runner
├── testing/             # Unit tests and reproducible GPD Win 4 benchmarking suite
├── update-center/       # Integration point for the original GTK Update Center (being recovered)
└── upstream/            # Version-pinned upstream dependencies, fetch script, and third-party notices
```

## Missing / Separately Recovered Components

The following original components are being recovered separately and have placeholder integration contracts rather than fabricated replacements:

1. **Original Gentoo ISO build kit** — see [installer/README.md](installer/README.md).
2. **Original GTK Update Center** — see [update-center/README.md](update-center/README.md).
3. **PSP-inspired graphical shell source** — see [shell/README.md](shell/README.md) for the IPC and lifecycle contracts exposed to the shell.

## Quick Verification (Host / CI)

```bash
# Run unit tests (no GPD Win 4 hardware required)
python3 -m unittest discover -s testing/unit -v

# Validate kernel config fragments against required GPD Win 4 drivers
python3 kernel/scripts/validate-config.py \
  --config kernel/configs/win4-7640u-cachyos.config \
  --required kernel/configs/required-drivers.txt

# Test the standalone power daemon in dry-run mode
PYTHONPATH=power python3 -m win4too_powerd.cli --dry-run list-profiles
```

## Documentation

- [Kernel Optimization Evaluation (Ryzen 5 7640U)](docs/KERNEL_EVALUATION.md)
- [Hardware Compatibility Audit (GPD Win 4)](hardware/README.md)
- [Installation Guide](docs/INSTALLATION.md)
- [In-Place System Upgrades](docs/IN_PLACE_UPGRADES.md)
- [Testing and Benchmarking Guide](docs/TESTING.md)
- [Recovery Guide](docs/RECOVERY.md)

## License

Win4too original scripts, configurations, and tooling are licensed under the **GNU General Public License v3.0** (see [LICENSE](LICENSE)). Upstream dependencies retain their respective licenses; see [upstream/THIRD_PARTY_NOTICES.md](upstream/THIRD_PARTY_NOTICES.md).
