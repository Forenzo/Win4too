# CachyOS Kernel Optimization Evaluation — AMD Ryzen 5 7640U (GPD Win 4)

This document evaluates each CachyOS kernel optimization against Win4too's core design principle: **prioritize performance per watt on a 45.62 Wh battery with 16 GB shared RAM**, rather than blindly adopting desktop throughput defaults.

## Evaluation Matrix

| Optimization | Upstream Support (`Szowisz/CachyOS-kernels` & CachyOS) | Battery / Perf-per-Watt Assessment on Ryzen 5 7640U | Win4too Default |
| --- | --- | --- | --- |
| **Zen 4 compilation (`mzen4` / `-march=znver4`)** | Supported (`USE="mzen4"`, `CONFIG_MZEN4=y`) | **Positive.** Better instruction scheduling and AVX2/Zen 4 codegen allow cores to finish bursts faster and return to deep C-states sooner ("race to idle"). | **Enabled** |
| **Clang ThinLTO (`clang llvm-lto-thin`)** | Supported (`CONFIG_LTO_CLANG_THIN=y`) | **Positive.** Improves cross-TU inlining and code density without Full LTO's extreme RAM and CI build-time overhead. Paired with `-O2` rather than `-O3` to avoid i-cache bloat. | **Enabled** |
| **AutoFDO & Propeller** | Supported in `cachyos-kernel` (`USE="autofdo propeller"`, Clang-only) | **Deferred / Experimental.** Requires capturing representative gaming/handheld hardware profiles (LBR/BRS) on real Zen 4 silicon; generic desktop profiles do not guarantee handheld battery gains. | **Disabled by default** (opt-in once Win 4 profiles are captured) |
| **LAVD & `sched_ext` (`scx`)** | Supported (`CONFIG_SCHED_CLASS_EXT=y` + `sched-ext/scx`) | **High potential.** `scx_lavd` offers `--powersave` (core compaction) and `--autopower` modes specifically designed for handheld frame pacing + power savings. Built-in BORE/EEVDF remains automatic fallback if `scx` exits. | **Kernel support enabled; userspace toggle via `win4too-powerd`** |
| **AMD P-State & EPP** | Mainline (`CONFIG_X86_AMD_PSTATE=y`, `DEFAULT_MODE=3`) | **Essential.** Active P-State with EPP (`power`, `balance_power`, `balance_performance`, `performance`) is the single highest-impact kernel knob for Phoenix 7640U battery life. | **Enabled (`active` mode)** |
| **Preemption & Timer Frequency** | CachyOS desktop defaults to `1000 Hz` + `NO_HZ_FULL` | **Desktop defaults hurt battery life.** `1000 Hz` increases idle wakeups; `NO_HZ_FULL` adds overhead on a 6-core APU. **300 Hz + `NO_HZ_IDLE` + `PREEMPT`** divides evenly into 30/50/60/120 Hz displays while reducing idle power. | **`HZ_300` + `NO_HZ_IDLE` + `PREEMPT`** |
| **NTSync (`CONFIG_NTSYNC`)** | Mainline / CachyOS (`CONFIG_NTSYNC=y`) | **Positive.** Reduces Wine/Proton synchronization syscall overhead compared to `esync`/`fsync`, lowering CPU wattage in Windows games. | **Enabled** |
| **Memory Management & Reclaim** | MGLRU (`CONFIG_LRU_GEN_ENABLED=y`), ZRAM (`zstd`), THP | **Mixed — THP requires care.** MGLRU and `zstd` ZRAM help 16 GB shared RAM/VRAM significantly, but CachyOS's `THP=always` can inflate memory footprint and trigger reclaim stalls. | **MGLRU + `zstd` ZRAM + `THP=madvise`** |
| **AMDGPU Power Management** | `amdgpu` DC/DPM + `amd_pmc` (s0ix) | **Essential.** Proper DPM scaling (`low`/`auto`) and `amd_pmc` s0ix residency directly govern idle and low-TDP battery drain on Radeon 760M. | **Enabled** |
| **GPD-Specific Hardware Support** | Mainline `gpd-fan` (`CONFIG_SENSORS_GPD=m`), `drm_panel_orientation_quirks`, `xpad`, `iio` | **Essential.** Mainline drivers avoid fragile DKMS builds and eliminate any need for unsafe raw EC writes. | **Enabled** |

## Preserving the Recovery Kernel

Because CachyOS kernels evolve rapidly (6.18 LTS and 7.3+ branches), Win4too **always** keeps a conventional Gentoo recovery kernel (`sys-kernel/gentoo-kernel-bin` or `sys-kernel/gentoo-kernel` with `win4-recovery.config`) installed alongside `sys-kernel/cachyos-kernel`. Experimental builds are never auto-promoted to `stable` until physically verified on GPD Win 4 hardware.
