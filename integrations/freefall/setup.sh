#!/usr/bin/env bash
set -euo pipefail
umask 077
here=$(cd -- "$(dirname -- "$0")" && pwd)
pin=67d375713405aab12cea4bc5eadab121d822af71
target=${1:-"$here/.local"}
python=${PYTHON:-python3}
"$python" -c 'import sys; sys.exit("Python 3.11+ required" if sys.version_info < (3, 11) else 0)'
mkdir -p -- "$(dirname -- "$target")"
mkdir -- "$target" || { echo 'Choose a new, empty installation path.' >&2; exit 1; }
target=$(cd -- "$target" && pwd)
src=$target/freefall
origin=$here/../../upstream/freefall
if ! git -C "$origin" rev-parse -q --verify "$pin^{commit}" >/dev/null 2>&1; then
  origin=https://github.com/walidboulanouar/freefall.git
fi
git clone --no-checkout "$origin" "$src"
git -C "$src" checkout -q --detach "$pin"
[[ $(git -C "$src" rev-parse HEAD) == "$pin" ]]
git -C "$src" apply --check "$here/freefall-mirix.patch"
git -C "$src" apply "$here/freefall-mirix.patch"
"$python" -m venv "$target/venv"
venv=$target/venv/bin
if [[ ! -d "$venv" ]]; then venv=$target/venv/Scripts; fi
"$venv/python" -m pip install -e "${src}[dev]" aiohttp==3.14.5
"$venv/python" -m pip check
printf 'Freefall %s + MIRIX installed. Test: "%s/python" -m pytest -q "%s/tests"\n' "$pin" "$venv" "$here"
