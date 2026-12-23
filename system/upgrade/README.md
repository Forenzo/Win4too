# Win4too In-Place System Upgrade Runner

[`win4too-upgrade.sh`](win4too-upgrade.sh) provides a safe, Gentoo-native in-place upgrade workflow that can be invoked directly from the terminal or used as the backend by the separately recovered GTK Update Center.

## Safety Guarantees

1. **Pre-flight checks:** Verifies sufficient free space on `/` and `/boot`, checks battery charge (warns or blocks below 30% unless on AC or `--allow-low-battery`), and confirms a conventional Gentoo recovery kernel is installed in `/boot`.
2. **Recovery kernel preservation:** Never unmerges or overwrites `sys-kernel/gentoo-kernel` / `sys-kernel/gentoo-kernel-bin` during an experimental kernel upgrade.
3. **Binary-first (`--getbinpkg`):** Prefers Portage `gpkg` binary packages so handheld users avoid multi-hour on-device compiles unless explicitly opting into source builds (`--from-source`).
4. **Channel isolation:** Defaults to `stable`; `experimental` (CachyOS kernel builds) requires explicit `--channel experimental`.
5. **Pre-upgrade state recording:** Writes a timestamped manifest of installed packages (`qlist -Iv` / `/var/db/pkg`) and `/boot` entries to `/var/lib/win4too/upgrades/` before applying changes.

See [docs/IN_PLACE_UPGRADES.md](../../docs/IN_PLACE_UPGRADES.md) for the full design.
