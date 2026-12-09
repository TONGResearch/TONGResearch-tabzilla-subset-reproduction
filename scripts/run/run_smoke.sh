#!/usr/bin/env bash
set -euo pipefail

python="$HOME/.venvs/tabzilla-repro/bin/python"
upstream="$HOME/src/tabzilla"
data_root="$HOME/data/tabzilla-repro"
pinned=dd2f32cee8c404b30f61efa55577572c6680ab99
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$script_dir/../.." && pwd -P)"

case "${1:-}" in
    lightgbm|upstream) mode="$1" ;;
    *) printf 'Usage: bash %s {lightgbm|upstream}\n' "$0" >&2; exit 2 ;;
esac

revision="$(git -C "$upstream" rev-parse HEAD)"
if [[ "$revision" != "$pinned" ]]; then
    printf 'Expected TabZilla %s at %s\n' "$pinned" "$upstream" >&2
    exit 1
fi
mkdir -p "$data_root"
scratch="$(mktemp -d "$data_root/stage5-$mode.XXXXXXXX")"
printf 'Stage 5 smoke outputs: %s\n' "$scratch"

if [[ "$mode" == lightgbm ]]; then
    scratch_repo="$scratch/repo"
    scratch_data="$scratch/data"
    mkdir -p "$scratch_repo/configs" "$scratch_repo/scripts/run" "$scratch_repo/docs/data"
    cp "$repo/configs/run_experiment.py" "$scratch_repo/configs/"
    cp "$repo/scripts/run/run_all.sh" "$scratch_repo/scripts/run/"
    cp "$repo/docs/data/task-manifest.json" "$repo/docs/data/split-hashes.md" "$scratch_repo/docs/data/"

    task_info="$("$python" -B - "$repo" "$scratch_repo" <<'PY'
import json
from pathlib import Path
import sys

import yaml

repo, scratch = map(Path, sys.argv[1:])
manifest = json.loads((scratch / "docs/data/task-manifest.json").read_text())
selected = set(manifest["selected_task_ids"])
smallest = min(
    (row for row in manifest["tasks"] if row["task_id"] in selected),
    key=lambda row: (row["NumberOfInstances"], row["task_id"]),
)
config = yaml.safe_load((repo / "configs/experiments.yml").read_text())
if config["search"]["n_random_trials"] != 30 or config["search"]["hparam_seed"] != 0:
    raise SystemExit("Expected the audited 30-trial search with hparam_seed=0.")
if config["replay_training_seeds"] != [1, 2]:
    raise SystemExit("Expected the audited replay training seeds [1, 2].")
(scratch / "configs/experiments.yml").write_text(yaml.safe_dump(config, sort_keys=False))
print(smallest["task_id"], f"openml__{smallest['dataset_name']}__{smallest['task_id']}")
PY
)"
    read -r task_id dataset_name <<< "$task_info"
    mkdir -p "$scratch_data/datasets"
    cp -r "$data_root/datasets/$dataset_name" "$scratch_data/datasets/"
    export PYTHONUNBUFFERED=1
    failed=0
    for run_id in first second; do
        command=(bash "$scratch_repo/scripts/run/run_all.sh" --model LightGBM --task-id "$task_id"
                 --upstream "$upstream" --data-root "$scratch_data" --run-id "$run_id")
        if [[ -x /usr/bin/time ]]; then
            /usr/bin/time -v "${command[@]}" 2>&1 | tee "$scratch/$run_id.log" || failed=1
        else
            { time "${command[@]}"; } 2>&1 | tee "$scratch/$run_id.log" || failed=1
        fi
    done
    "$python" -B "$script_dir/compare_lightgbm.py" "$scratch" "$dataset_name" || failed=1
    exit "$failed"
fi

test_clone="$scratch/tabzilla"
git clone --shared --no-checkout "$upstream" "$test_clone"
git -C "$test_clone" checkout --detach "$pinned"
cd "$test_clone/TabZilla"
summary="$scratch/upstream-summary.tsv"
printf 'Test\tExit status\tOutcome\tConfig override\n' > "$summary"
printf 'Upstream test summary: %s\n' "$summary"
failed=0

check_upstream_log() {
    "$python" -B - "$@" <<'PY'
from pathlib import Path
import re
import sys

path = Path(sys.argv[1])
status = int(sys.argv[2])
model, override = sys.argv[3:]
log = path.read_text(encoding="utf-8", errors="replace")
sections = re.split(r"(?m)^={70}\n(?=(?:FAIL|ERROR): test_alg )", log, maxsplit=1)
training = sections[0]
report = sections[1] if len(sections) == 2 else ""
exception_line = r"(?m)^(?:\w+\.)*(?:\w*Error|\w*Exception):[^\n]*$"
training_errors = re.findall(exception_line, training)
if status == 0 and not report and not training_errors and re.search(r"(?m)^OK$", log):
    print("passed")
    sys.exit(0)
if status != 1 or override != "none":
    sys.exit(f"Unexpected {model} result ({override}). See {path}")

headers = re.findall(r"(?m)^(FAIL|ERROR): (.+)$", report)
reported_errors = re.findall(exception_line, report)
empty_timers = "AssertionError: 'train' not found in dict_keys([])"
if model in {"rtdl_FTTransformer", "MLP"}:
    datasets = {
        "openml__collins__3567", "openml__dermatology__35", "openml__credit-approval__29",
        "openml__sonar__39", "openml__analcatdata_dmft__3560",
    }
    expected_headers = {
        ("FAIL", f"test_alg (__main__.TestExperiment) (model='{model}', dataset='{dataset}')")
        for dataset in datasets
    }
    device_mismatch = (
        "RuntimeError: module must have its parameters and buffers on device cuda:0 "
        "(device_ids[0]) but found one of them on device: cpu"
    )
    if (
        len(headers) == len(datasets) and set(headers) == expected_headers
        and reported_errors == [empty_timers] * len(datasets)
        and len(training_errors) >= len(datasets) and set(training_errors) == {device_mismatch}
        and "FAILED (failures=5)" in report.splitlines()
    ):
        print("known_upstream_cpu_dataparallel")
        sys.exit(0)
    sys.exit(f"Unexpected {model} failure. See {path}")

collins = "(model='TabPFNModel', dataset='openml__collins__3567')"
class_limit = r"""ValueError: \((['"])The number of classes for this classifier is restricted to \1, \d+\)"""
if (
    model != "TabPFNModel" or len(headers) != 1 or not headers[0][1].endswith(collins)
    or "test_alg (" not in headers[0][1]
    or any(not re.fullmatch(class_limit, error) for error in training_errors)
):
    sys.exit(f"Unexpected TabPFN result. See {path}")

kind, _ = headers[0]
summary = "FAILED (failures=1)" if kind == "FAIL" else "FAILED (errors=1)"
if kind == "FAIL":
    # TabZilla records the fit exception, then its test asserts on empty timers.
    expected = (
        reported_errors == [empty_timers]
        and bool(training_errors)
        and "transformer_prediction_interface.py" in training
    )
else:
    expected = (
        len(reported_errors) == 1
        and re.fullmatch(class_limit, reported_errors[0]) is not None
        and "transformer_prediction_interface.py" in report
    )
if not expected or summary not in report.splitlines():
    sys.exit(f"Unexpected TabPFN failure. See {path}")
print("accepted_collins_class_limit")
PY
}

run_test() {
    local label="$1" model="$2" override="$3" log outcome
    local -a statuses
    shift 3
    log="$scratch/$label.log"
    if "$python" -B -u "$@" 2>&1 | tee "$log"; then
        statuses=(0 0)
    else
        statuses=("${PIPESTATUS[@]}")
    fi
    if (( statuses[1] != 0 )); then
        outcome=log_write_failed
        failed=1
    elif [[ "$model" == TabPFNModel || "$model" == rtdl_FTTransformer || "$model" == MLP ]]; then
        if ! outcome="$(check_upstream_log "$log" "${statuses[0]}" "$model" "$override")"; then
            outcome=failed
            failed=1
        fi
    elif (( statuses[0] != 0 )); then
        outcome=failed
        failed=1
    else
        outcome=passed
    fi
    printf '%s\t%s\t%s\t%s\n' "$label" "${statuses[0]}" "$outcome" "$override" | tee -a "$summary"
}
run_test test_experiments '' none -m unittest unittests.test_experiments
for model in XGBoost CatBoost LightGBM rtdl_FTTransformer MLP TabPFNModel; do
    run_test "test_$model" "$model" none -m unittests.test_alg "$model"
done

"$python" -B -c 'import torch; assert torch.cuda.is_available(), "CUDA is required for the GPU override"'
"$python" -B - unittests/test_config.yml <<'PY'
from pathlib import Path
import re
import sys

path = Path(sys.argv[1])
updated, count = re.subn(rb"(?m)^use_gpu: False(?=\r?$)", b"use_gpu: True", path.read_bytes())
if count != 1:
    sys.exit(f"Expected exactly one 'use_gpu: False' in {path}")
path.write_bytes(updated)
PY
for model in rtdl_FTTransformer MLP; do
    run_test "test_${model}_gpu" "$model" 'use_gpu: True' -m unittests.test_alg "$model"
done
exit "$failed"
