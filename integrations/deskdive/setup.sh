#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
source ../../python.sh
python=$(find_python)
pin=e7af275473f7f1c527a179fd448a9b01c5bb7a51
origin=${DESKDIVE_SRC:-../../upstream/DeskDive}
if [[ -z ${DESKDIVE_SRC:-} ]] && ! git -C "$origin" rev-parse -q --verify "$pin^{commit}" >/dev/null 2>&1; then
    origin=https://github.com/lymvista/DeskDive.git
fi
mkdir -p .local
if [[ -e .local/deskdive ]]; then
    echo 'Move .local/deskdive aside before reinstalling; refusing to overwrite it.' >&2
    exit 1
fi
work=$(mktemp -d .local/checkout.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
git clone --no-checkout "$origin" "$work"
git -C "$work" checkout -q --detach "$pin"
test "$(git -C "$work" rev-parse HEAD)" = "$pin"
git -C "$work" apply --check "$PWD/mirix.patch"
git -C "$work" apply "$PWD/mirix.patch"
"$python" -m venv .local/venv
.local/venv/bin/python -m pip install 'aiohttp>=3.10,<4' 'pytest>=8,<10'
export CARGO_PROFILE_DEV_DEBUG=${CARGO_PROFILE_DEV_DEBUG:-0}
cargo build --locked --manifest-path "$work/Cargo.toml" --target-dir .local/target
mv "$work" .local/deskdive
echo 'Patched DeskDive is ready. Configure deskdive.toml and export credentials before running.'
