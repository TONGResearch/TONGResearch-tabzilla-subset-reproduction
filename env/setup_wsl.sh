#!/usr/bin/env bash
# Build the Stage 3 environment inside WSL2 Ubuntu 22.04.
#
# Prerequisites, run once by the author (needs the Ubuntu password):
#   sudo apt-get update && sudo apt-get install -y python3.10-venv git libgomp1
#
# Usage, from the repository root inside WSL:
#   bash env/setup_wsl.sh
#
# The virtual environment and the upstream clone live in the Linux home directory, not on /mnt/d,
# because the Windows drive is slow from WSL. Override with VENV=... or UPSTREAM_DIR=...
set -euo pipefail

UPSTREAM_URL="https://github.com/naszilla/tabzilla.git"
UPSTREAM_REV="dd2f32cee8c404b30f61efa55577572c6680ab99"
VENV="${VENV:-$HOME/.venvs/tabzilla-repro}"
UPSTREAM_DIR="${UPSTREAM_DIR:-$HOME/src/tabzilla}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$REPO/results/raw/env"

python3.10 --version
# Ubuntu ships venv without ensurepip unless python3.10-venv is installed; creating a venv would then fail.
python3.10 -c "import ensurepip" 2> /dev/null || { echo "python3.10-venv is missing; see the prerequisites above" >&2; exit 1; }

# Upstream code, pinned. An existing clone is reused only if it is at the pinned revision.
if [ ! -d "$UPSTREAM_DIR/.git" ]; then
    mkdir -p "$(dirname "$UPSTREAM_DIR")"
    git clone "$UPSTREAM_URL" "$UPSTREAM_DIR"
fi
git -C "$UPSTREAM_DIR" checkout --detach "$UPSTREAM_REV"
test "$(git -C "$UPSTREAM_DIR" rev-parse HEAD)" = "$UPSTREAM_REV"
test -z "$(git -C "$UPSTREAM_DIR" status --porcelain)" || { echo "upstream clone has local changes" >&2; exit 1; }

# Virtual environment with the pinned packages. pip itself is not upgraded; its version is recorded.
if [ ! -x "$VENV/bin/python" ]; then
    python3.10 -m venv "$VENV"
fi
"$VENV/bin/python" -m pip --version
"$VENV/bin/python" -m pip install -r "$REPO/env/requirements.txt"

# TabPFN checkpoint. tabpfn 0.1.8 downloads it on first use from the main branch of automl/TabPFN, which no
# longer has the file (removed in 599b786, 2025-01-07), and saves whatever comes back, here an HTML page.
# Fetch it from the commit that added it and check its git blob hash. tabpfn 0.1.8 looks for the epoch_100 name.
TABPFN_REV="ed2908009f8fc23b5fc553637c92d46ee95d76c8"
TABPFN_BLOB="54637234840a3dcddac71634f7acb64c5aeb1ea4"
CKPT_DIR="$("$VENV/bin/python" -c 'import os, tabpfn; print(os.path.join(os.path.dirname(tabpfn.__file__), "models_diff"))')"
CKPT="$CKPT_DIR/prior_diff_real_checkpoint_n_0_epoch_100.cpkt"
if [ ! -f "$CKPT" ] || [ "$(git hash-object "$CKPT")" != "$TABPFN_BLOB" ]; then
    mkdir -p "$CKPT_DIR"
    rm -f "$CKPT"
    curl -fL --retry 10 -C - -o "$CKPT.part" \
        "https://github.com/automl/TabPFN/raw/$TABPFN_REV/tabpfn/models_diff/prior_diff_real_checkpoint_n_0_epoch_42.cpkt"
    test "$(git hash-object "$CKPT.part")" = "$TABPFN_BLOB" || { echo "TabPFN checkpoint hash mismatch" >&2; exit 1; }
    mv "$CKPT.part" "$CKPT"
fi
echo "TabPFN checkpoint verified: blob $TABPFN_BLOB from automl/TabPFN@$TABPFN_REV"

mkdir -p "$OUT"
"$VENV/bin/python" -m pip freeze > "$OUT/pip-freeze.txt"
"$VENV/bin/python" -m pip check > "$OUT/pip-check.txt" 2>&1 || true
echo "Environment ready: $VENV"
echo "Upstream code: $UPSTREAM_DIR at $UPSTREAM_REV"
echo "Next: $VENV/bin/python scripts/env/check_env.py --upstream $UPSTREAM_DIR"
