#!/usr/bin/env bash
set -euo pipefail
umask 077
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=67d375713405aab12cea4bc5eadab121d822af71
source "$here/../../python.sh"
python=$(find_python)
target=${1:-"$here/.local"}
mkdir -p -- "$target"
target=$(cd -- "$target" && pwd)
src=$target/freefall
patch=$here/freefall-mirix.patch
# The patched source appears only once it is complete, so an interrupted setup can simply be run again.
if [[ ! -e $src ]]; then
  origin=$here/../../upstream/freefall
  if ! git -C "$origin" rev-parse -q --verify "$pin^{commit}" >/dev/null 2>&1; then
    origin=https://github.com/walidboulanouar/freefall.git
  fi
  staging=$(mktemp -d "$target/checkout.XXXXXXXX")
  trap 'rm -rf -- "$staging"' EXIT
  git clone --no-checkout "$origin" "$staging"
  git -C "$staging" checkout -q --detach "$pin"
  git -C "$staging" apply --check "$patch"
  git -C "$staging" apply "$patch"
  mv -- "$staging" "$src"
  trap - EXIT
fi
if [[ $(git -C "$src" rev-parse HEAD) != "$pin" ]] || ! git -C "$src" apply --check --reverse "$patch"; then
  echo "Unexpected files in $src. Move that folder aside and retry." >&2
  exit 1
fi
"$python" -m venv "$target/venv"
venv=$target/venv/bin
if [[ ! -d "$venv" ]]; then venv=$target/venv/Scripts; fi
"$venv/python" -m pip install -e "${src}[dev]" aiohttp==3.14.5
"$venv/python" -m pip check
printf 'Freefall %s + MIRIX installed. Test: "%s/python" -m pytest -q "%s/tests"\n' "$pin" "$venv" "$here"
