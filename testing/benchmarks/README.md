# Win4too Reproducible GPD Win 4 Benchmarking Suite

This suite runs directly on the **GPD Win 4 (Ryzen 5 7640U / Radeon 760M / 45.62 Wh)** to compare performance-per-watt across operating systems and kernel configurations without fabricating results.

## Verification Levels

Every JSON result produced by [`win4-bench.py`](win4-bench.py) records `verification_level`:
- `simulated`: Dry-run harness verification (CI / non-hardware smoke test).
- `unverified_host`: Executed live on a non-GPD-Win-4 Linux host.
- `hardware_verified`: Executed live on physical GPD Win 4 silicon (DMI `G1618-04` / `WIN 4`).

## Controlled Comparison Matrix

Keep resolution (`1920x1080`), refresh rate (`60 Hz`), brightness (`60%`), Wi-Fi state, and in-game settings identical across all four comparison targets:

1. `win4too-original` — Original Win4too Gentoo configuration
2. `cachyos-handheld` — CachyOS Handheld Edition
3. `bazzite` — Bazzite
4. `win4too-optimized` — Optimized Win4too (`cachyos-kernel` + `win4too-powerd`)

### Supported TDP Comparison Points

`5 W`, `8 W`, `12 W`, `15 W`, `20 W`, `28 W` (where supported by hardware/SMU).

## Example On-Device Commands

```bash
# 1. Idle battery discharge (5-minute run on battery, 60% brightness)
python3 testing/benchmarks/win4-bench.py \
  --mode idle --target win4too-optimized --tdp-w 5 --duration 300 \
  --output testing/benchmarks/results/idle-5w.json

# 2. Gaming workload with MangoHud CSV frame-time capture at 15 W
python3 testing/benchmarks/win4-bench.py \
  --mode workload --target win4too-optimized --tdp-w 15 --duration 180 \
  --workload-name "example-game-1080p-med" \
  --mangohud-csv ~/mangohud-15w.csv \
  --output testing/benchmarks/results/game-15w.json

# 3. Boot time capture
python3 testing/benchmarks/win4-bench.py \
  --mode boot --target win4too-optimized \
  --output testing/benchmarks/results/boot.json
```
