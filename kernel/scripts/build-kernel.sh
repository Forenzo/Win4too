#!/usr/bin/env bash
# Reproducible Win4too experimental CachyOS kernel build helper.
# Fetches pinned upstream sources (or uses a pre-fetched source tree), applies
# the Win4too 7640U config fragment, validates required drivers, compiles bzImage
# and modules with Clang ThinLTO (or GCC fallback), packages artifacts, generates
# SHA-256 checksums, and records upstream revisions + compiler metadata.
#
# Usage:
#   ./kernel/scripts/build-kernel.sh \
#     --kernel-series 6.18 \
#     --kernel-version 6.18.69 \
#     --tagrel 1 \
#     --out-dir out/kernel \
#     [--compiler clang|gcc] \
#     [--config-only]

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
KERNEL_SERIES="6.18"
KERNEL_VERSION="6.18.69"
TAGREL="1"
COMPILER="clang"
OUT_DIR="${REPO_ROOT}/out/kernel"
WORK_DIR="${REPO_ROOT}/.work/kernel-build"
CONFIG_ONLY=0
JOBS="$(nproc 2>/dev/null || echo 4)"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --kernel-series) KERNEL_SERIES="$2"; shift 2 ;;
    --kernel-version) KERNEL_VERSION="$2"; shift 2 ;;
    --tagrel) TAGREL="$2"; shift 2 ;;
    --compiler) COMPILER="$2"; shift 2 ;;
    --out-dir) OUT_DIR="$2"; shift 2 ;;
    --work-dir) WORK_DIR="$2"; shift 2 ;;
    --jobs) JOBS="$2"; shift 2 ;;
    --config-only) CONFIG_ONLY=1; shift ;;
    -h|--help) sed -n '2,18p' "$0"; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done

mkdir -p "$OUT_DIR" "$WORK_DIR"

TARBALL_NAME="cachyos-${KERNEL_VERSION}-${TAGREL}.tar.gz"
TARBALL_URL="https://github.com/CachyOS/linux/releases/download/cachyos-${KERNEL_VERSION}-${TAGREL}/${TARBALL_NAME}"
TARBALL_PATH="${WORK_DIR}/${TARBALL_NAME}"
SRC_DIR="${WORK_DIR}/cachyos-${KERNEL_VERSION}-${TAGREL}"

echo "[build-kernel] Fetching CachyOS pre-patched tarball: ${TARBALL_URL}"
if [[ ! -f "$TARBALL_PATH" ]]; then
  curl -fL --retry 3 -o "$TARBALL_PATH" "$TARBALL_URL"
fi

if [[ ! -d "$SRC_DIR" ]]; then
  tar -xzf "$TARBALL_PATH" -C "$WORK_DIR"
fi

# Fetch pinned upstream reference configs from CachyOS/linux-cachyos
"${REPO_ROOT}/upstream/fetch-upstream.sh" --dest "${WORK_DIR}/upstream" cachyos-linux-cachyos

BASE_CONFIG="${WORK_DIR}/upstream/cachyos-linux-cachyos/linux-cachyos-lts/config"
if [[ "$KERNEL_SERIES" != "6.18" ]]; then
  BASE_CONFIG="${WORK_DIR}/upstream/cachyos-linux-cachyos/linux-cachyos-deckify/config"
fi
if [[ ! -f "$BASE_CONFIG" ]]; then
  echo "ERROR: Base CachyOS config not found at ${BASE_CONFIG}" >&2
  exit 1
fi

MAKE_ARGS=("-C" "$SRC_DIR" "-j${JOBS}")
if [[ "$COMPILER" == "clang" ]]; then
  MAKE_ARGS+=("LLVM=1" "LLVM_IAS=1")
  COMPILER_VERSION="$(clang --version | head -n 1)"
  LD_VERSION="$(ld.lld --version | head -n 1)"
else
  COMPILER_VERSION="$(gcc --version | head -n 1)"
  LD_VERSION="$(ld --version | head -n 1)"
fi

echo "[build-kernel] Merging base config (${BASE_CONFIG}) with Win4too 7640U fragment"
cp "$BASE_CONFIG" "${SRC_DIR}/.config"

# Merge Win4too fragment using kernel's merge_config.sh
(
  cd "$SRC_DIR"
  ./scripts/kconfig/merge_config.sh -m .config "${REPO_ROOT}/kernel/configs/win4-7640u-cachyos.config"
  if [[ "$COMPILER" != "clang" ]]; then
    ./scripts/config --disable LTO_CLANG_THIN --enable LTO_NONE
  fi
  ./scripts/config --set-str LOCALVERSION "-win4too-exp"
)
make "${MAKE_ARGS[@]}" olddefconfig

echo "[build-kernel] Validating required GPD Win 4 drivers against merged .config"
python3 "${REPO_ROOT}/kernel/scripts/validate-config.py" \
  --config "${SRC_DIR}/.config" \
  --required "${REPO_ROOT}/kernel/configs/required-drivers.txt" \
  --json > "${OUT_DIR}/driver-validation.json"

cp "${SRC_DIR}/.config" "${OUT_DIR}/config-win4too-${KERNEL_VERSION}"

if [[ "$CONFIG_ONLY" -eq 1 ]]; then
  echo "[build-kernel] --config-only set; stopping after config merge and validation."
  exit 0
fi

echo "[build-kernel] Compiling bzImage and modules (${COMPILER}, -j${JOBS})"
make "${MAKE_ARGS[@]}" bzImage modules

PKG_ROOT="${WORK_DIR}/pkgroot"
rm -rf "$PKG_ROOT"
mkdir -p "${PKG_ROOT}/boot"
cp "${SRC_DIR}/arch/x86/boot/bzImage" "${PKG_ROOT}/boot/vmlinuz-${KERNEL_VERSION}-win4too-exp"
cp "${SRC_DIR}/System.map" "${PKG_ROOT}/boot/System.map-${KERNEL_VERSION}-win4too-exp"
cp "${SRC_DIR}/.config" "${PKG_ROOT}/boot/config-${KERNEL_VERSION}-win4too-exp"

make "${MAKE_ARGS[@]}" INSTALL_MOD_PATH="$PKG_ROOT" INSTALL_MOD_STRIP=1 modules_install

ARTIFACT_TAR="${OUT_DIR}/win4too-kernel-${KERNEL_VERSION}-r${TAGREL}-znver4-${COMPILER}-experimental.tar.zst"
tar --zstd -cf "$ARTIFACT_TAR" -C "$PKG_ROOT" .

# Generate SHA-256 checksums
(
  cd "$OUT_DIR"
  sha256sum "$(basename "$ARTIFACT_TAR")" "config-win4too-${KERNEL_VERSION}" "driver-validation.json" > SHA256SUMS
)

# Record build provenance manifest
WIN4TOO_REV="$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null || echo unknown)"
UPSTREAM_CONFIG_REV="$(git -C "${WORK_DIR}/upstream/cachyos-linux-cachyos" rev-parse HEAD)"
cat > "${OUT_DIR}/build-metadata.json" <<EOF
{
  "channel": "experimental",
  "auto_promote_to_stable": false,
  "verification_level": "compiled",
  "target_hardware": "GPD Win 4 (Ryzen 5 7640U / Radeon 760M)",
  "kernel_version": "${KERNEL_VERSION}",
  "cachyos_tagrel": "${TAGREL}",
  "tarball_url": "${TARBALL_URL}",
  "win4too_commit": "${WIN4TOO_REV}",
  "upstream_linux_cachyos_commit": "${UPSTREAM_CONFIG_REV}",
  "compiler": "${COMPILER}",
  "compiler_version": "${COMPILER_VERSION}",
  "linker_version": "${LD_VERSION}",
  "built_at_utc": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "artifact": "$(basename "$ARTIFACT_TAR")"
}
EOF

echo "[build-kernel] Experimental build complete: ${ARTIFACT_TAR}"
