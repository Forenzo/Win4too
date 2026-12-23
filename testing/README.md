# Win4too Testing & Verification

Win4too separates verification into three explicit tiers:

1. **Simulated / Unit Tests (`testing/unit/`):** Deterministic Python `unittest` suites runnable on any Linux host or GitHub Actions runner without GPD Win 4 hardware.
2. **Compiled Verification (`.github/workflows/kernel-build.yml`, `binpkg-build.yml`):** Automated kernel compilation, driver Kconfig validation, and Gentoo `gpkg` binary package builds.
3. **Physically Verified (`testing/benchmarks/`):** On-device GPD Win 4 (Ryzen 5 7640U) telemetry, battery drain, frame pacing, boot time, and suspend/resume testing.

Run all host unit tests:

```bash
python3 -m unittest discover -s testing/unit -v
```
