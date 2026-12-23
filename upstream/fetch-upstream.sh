#!/usr/bin/env bash
# Fetch and verify version-pinned upstream repositories declared in upstream/pins.json.
# Usage:
#   ./upstream/fetch-upstream.sh [--dest DIR] [dep_name ...]
# Example:
#   ./upstream/fetch-upstream.sh --dest .work/upstream cachyos-kernels-overlay cachyos-kernel-patches

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PINS_FILE="${SCRIPT_DIR}/pins.json"
DEST_DIR="${SCRIPT_DIR}/cache"
DEPS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dest)
      DEST_DIR="$2"
      shift 2
      ;;
    -h|--help)
      sed -n '2,7p' "$0"
      exit 0
      ;;
    *)
      DEPS+=("$1")
      shift
      ;;
  esac
done

if [[ ! -f "$PINS_FILE" ]]; then
  echo "ERROR: pins file not found: $PINS_FILE" >&2
  exit 1
fi

mkdir -p "$DEST_DIR"

if [[ ${#DEPS[@]} -eq 0 ]]; then
  mapfile -t DEPS < <(python3 -c 'import json,sys; d=json.load(open(sys.argv[1]))["dependencies"]; print("\n".join(d.keys()))' "$PINS_FILE")
fi

for dep in "${DEPS[@]}"; do
  read -r repo branch commit < <(
    python3 -c '
import json, sys
d = json.load(open(sys.argv[1]))["dependencies"]
if sys.argv[2] not in d:
    sys.exit(f"Unknown dependency: {sys.argv[2]}")
entry = d[sys.argv[2]]
print(entry["repository"], entry["branch"], entry["commit"])
' "$PINS_FILE" "$dep"
  )

  target="${DEST_DIR}/${dep}"
  echo "[upstream] Syncing ${dep} (${repo} @ ${commit})"

  if [[ ! -d "${target}/.git" ]]; then
    git init -q "$target"
    git -C "$target" remote add origin "$repo"
  fi

  # Fetch the exact pinned commit cleanly (shallow when supported by remote)
  if ! git -C "$target" cat-file -e "${commit}^{commit}" 2>/dev/null; then
    git -C "$target" fetch --depth=1 origin "$commit" || git -C "$target" fetch origin "$branch"
  fi

  git -C "$target" checkout -q --detach "$commit"
  actual="$(git -C "$target" rev-parse HEAD)"
  if [[ "$actual" != "$commit" ]]; then
    echo "ERROR: Commit mismatch for ${dep}: expected ${commit}, got ${actual}" >&2
    exit 1
  fi
  echo "[upstream] Verified ${dep} @ ${actual}"
done
