#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
root=$PWD
source ../../python.sh
python=$(find_python)
pin=ccca46659947037fbd21566807e83c683329b83c
source_repo=${OPEN_SKYDIVE_SRC:-../../upstream/open-skydive}
if [[ -z ${OPEN_SKYDIVE_SRC:-} ]] && ! git -C "$source_repo" rev-parse -q --verify "$pin^{commit}" >/dev/null 2>&1; then
    source_repo=https://github.com/Anil-matcha/open-skydive.git
fi
checkout=$root/.local/open-skydive
patch=$root/ltm-mirix.patch
mkdir -p .local
if [[ ! -e "$checkout" ]]; then
    staging=$(mktemp -d "$root/.local/checkout.XXXXXXXX")
    trap 'rm -rf -- "$staging"' EXIT
    git clone --no-checkout "$source_repo" "$staging"
    git -C "$staging" checkout -q --detach "$pin"
    git -C "$staging" apply --check "$patch"
    git -C "$staging" apply "$patch"
    cp src/openskydive/{longterm,mirix}.py "$staging/src/openskydive/"
    mv "$staging" "$checkout"
    trap - EXIT
fi
if [[ $(git -C "$checkout" rev-parse HEAD) != "$pin" ]] ||
   ! git -C "$checkout" apply --check --reverse "$patch" ||
   ! cmp -s src/openskydive/longterm.py "$checkout/src/openskydive/longterm.py" ||
   ! cmp -s src/openskydive/mirix.py "$checkout/src/openskydive/mirix.py"; then
    echo 'Unexpected local checkout. Move .local/open-skydive aside and retry.' >&2
    exit 1
fi
"$python" -m venv .venv
.venv/bin/python -m pip install -e "$checkout[dev]"
echo "Patched open-skydive $pin. Run .venv/bin/python -m pytest -q tests"
