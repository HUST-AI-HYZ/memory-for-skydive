#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
here=$PWD
pin=4c1b65e199a25457c8016cfb10d27100ceb5aba6
target=$here/.local/opensky
if [[ -e $target || -L $target ]]; then
  echo 'Move .local/opensky aside before reinstalling; nothing was overwritten.' >&2
  exit 1
fi
if [[ $(node -p 'process.versions.node.split(".")[0]') != 24 ]]; then
  echo 'Use Node.js 24 and npm.' >&2
  exit 1
fi
mkdir -p .local
stage=$(mktemp -d "$here/.local/checkout.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
origin=../../upstream/opensky
if ! git -C "$origin" rev-parse -q --verify "$pin^{commit}" >/dev/null 2>&1; then
  origin=https://github.com/saadkamal/opensky.git
fi
git clone --no-checkout "$origin" "$stage"
git -C "$stage" checkout --quiet --detach "$pin"
[[ $(git -C "$stage" rev-parse HEAD) == "$pin" ]]
git -C "$stage" apply --check "$here/opensky-mirix.patch"
git -C "$stage" apply "$here/opensky-mirix.patch"
cp mirix.js "$stage/app/headless/mirix.js"
(
  cd "$stage"
  node scripts/check-lockfile.js
  npm ci --ignore-scripts --no-audit --no-fund
)
mv -- "$stage" "$target"
trap - EXIT
echo 'Installed the patched CLI in .local/opensky. Run node --test tests/mirix.test.js.'
