#!/usr/bin/env bash
set -euo pipefail

repo="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)"
exec "$HOME/.venvs/tabzilla-repro/bin/python" -B -u "$repo/configs/run_experiment.py" "$@"
