# Win4too Testing & Benchmarking Guide

Win4too strictly distinguishes **simulated**, **compiled**, and **physically verified** results. Never treat host dry-runs or CI builds as physical GPD Win 4 battery or frame-time benchmarks.

## 1. Host / CI Unit Tests (`simulated`)

Runnable on any Linux machine or GitHub Actions runner:

```bash
# Unit tests for win4too-powerd, kernel config validator, and upstream pins
python3 -m unittest discover -s testing/unit -v

# Validate experimental kernel fragment against required Win 4 drivers
python3 kernel/scripts/validate-config.py \
  --config kernel/configs/win4-7640u-cachyos.config \
  --required kernel/configs/required-drivers.txt

# Dry-run power daemon CLI
PYTHONPATH=power python3 -m win4too_powerd.cli --dry-run status
PYTHONPATH=power python3 -m win4too_powerd.cli --dry-run set-profile retro

# Dry-run benchmark harness (verifies JSON output schema)
python3 testing/benchmarks/win4-bench.py --mode idle --duration 1 --dry-run --output /tmp/bench-smoke.json
```

## 2. Automated Kernel & Binpkg Compilation (`compiled`)

- **Experimental Kernel Build:** Trigger `.github/workflows/kernel-build.yml` (`workflow_dispatch`) with `config_only=true` for a fast config-merge + driver-validation check, or `config_only=false` for a full `bzImage` + modules build with SHA-256 checksums and provenance metadata.
- **Gentoo Binary Packages (`gpkg`):** Trigger `.github/workflows/binpkg-build.yml` (`workflow_dispatch`) to build Portage-compatible `gpkg` artifacts inside `gentoo/stage3:amd64-openrc`.

## 3. On-Device GPD Win 4 Benchmarking (`hardware_verified`)

Run directly on the GPD Win 4 (Ryzen 5 7640U / 45.62 Wh battery) with consistent resolution (`1920x1080`), refresh rate (`60 Hz`), brightness (`60%`), and game settings across comparison targets (`win4too-original`, `cachyos-handheld`, `bazzite`, `win4too-optimized`) at `5, 8, 12, 15, 20, 28 W`:

```bash
# Hardware probe (read-only)
./hardware/scripts/hw-probe.sh

# Idle battery discharge test
python3 testing/benchmarks/win4-bench.py \
  --mode idle --target win4too-optimized --tdp-w 5 --duration 300 \
  --output testing/benchmarks/results/win4too-opt-idle-5w.json

# Workload test with MangoHud CSV
python3 testing/benchmarks/win4-bench.py \
  --mode workload --target win4too-optimized --tdp-w 15 --duration 180 \
  --workload-name "game-1080p-med" --mangohud-csv ~/mangohud.csv \
  --output testing/benchmarks/results/win4too-opt-game-15w.json
```
