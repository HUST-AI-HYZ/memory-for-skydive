#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
case ${1:-agent} in
  agent|watch) ;;
  *) echo 'Usage: ./setup.sh [agent|watch]' >&2; exit 2 ;;
esac
python=${PYTHON:-python3.11}
if [[ ${OFFLINE:-0} == 1 ]]; then
  "$python" -m venv --system-site-packages .venv
  export PIP_NO_INDEX=1 PIP_NO_BUILD_ISOLATION=0
else
  "$python" -m venv .venv
fi
pip_install() { .venv/bin/python -m pip install "$@"; }
if [[ ${1:-agent} == watch ]]; then
  pip_install 'aiohttp>=3.9' 'Pillow>=10.1'
  exit
fi

pin=8d673ee158051a493ca46a85717bafa3e58d934f
repo=.local/openskydive
if [[ ! -d $repo/.git ]]; then
  if [[ -n ${OPENSKYDIVE_SRC:-} ]]; then
    src=$(cd "$OPENSKYDIVE_SRC" && pwd -P)
    export TRUSTED_GIT_DIR="$src/.git"
    git clone --no-local --no-checkout -u "git -c safe.directory=\"\$TRUSTED_GIT_DIR\" upload-pack" "$src" "$repo"
  elif git -C upstream/openskydive rev-parse -q --verify "$pin^{commit}" >/dev/null 2>&1; then
    # The pinned submodule (original upstream). It is copied, never patched in place.
    git clone --no-checkout upstream/openskydive "$repo"
  else
    git clone --no-checkout https://github.com/wr-web/openskydive.git "$repo"
  fi
  git -C "$repo" checkout --detach "$pin"
fi
[[ $(git -C "$repo" rev-parse HEAD) == "$pin" ]] || { echo 'Unexpected openskydive revision' >&2; exit 1; }
patch=$PWD/ltm-mirix.patch
if ! git -C "$repo" apply --reverse --check "$patch" 2>/dev/null; then
  git -C "$repo" apply --check "$patch"
  git -C "$repo" apply "$patch"
fi
pip_install -e "${repo}[dev]"
