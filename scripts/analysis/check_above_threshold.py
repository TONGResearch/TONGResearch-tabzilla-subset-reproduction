"""Check the cells above the comparison threshold against the published trial rows.

For each cell above the threshold the script reports four things:

1. Published runs: how many times each hyperparameter source appears per fold. More than one
   copy means the published file holds several runs of the same search, and the reference
   selects over all of them.
2. Identical trials: how many local (trial, fold) results equal the published row with the
   same hyperparameter source (the first copy), on both validation and test accuracy.
   Local trial 0 is the default configuration; trial n >= 1 is `random_<n>_s0`.
3. Local value with the published choice: the local mean test accuracy when each fold takes
   the local result of the trial that the published reference selected.
4. Tie ranges: the lowest and highest mean test accuracy that any choice among trials tied
   on the best validation accuracy could give, for the published rows and the local run.
"""

import argparse
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
from statistics import mean
import sys

from reference_values import CSV_SHA256, FOLDS, ROOT, sha256, write_bytes
from audit.recompute_table23 import num
from data.select_tasks import FOLD_SUFFIX, TASK_SUFFIX

TOLERANCE = 1e-9


def trial_source(trial):
    return "default" if trial == 0 else f"random_{trial}_s0"


def source_trial(source):
    if source == "default":
        return 0
    name, number, seed = source.split("_")
    if name != "random" or seed != "s0":
        raise ValueError(f"Unexpected hyperparameter source: {source}")
    return int(number)


def published_rows(csv_path, cells):
    """Return the published rows per (task, model, fold) in file order."""
    rows = defaultdict(list)
    with csv_path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if row["target_type"] not in ("binary", "classification"):
                continue
            task_match = TASK_SUFFIX.fullmatch(row["dataset_name"])
            if not task_match or (task := int(task_match[1]), row["alg_name"]) not in cells:
                continue
            fold = int(FOLD_SUFFIX.fullmatch(row["dataset_fold_id"])[2])
            rows[(task, row["alg_name"], fold)].append(
                (row["hparam_source"], num(row["Accuracy__val"]), num(row["Accuracy__test"]))
            )
    return rows


def ties(entries):
    """Return (validation-best entries) from a list of (source, val, test), skipping missing values."""
    valid = [entry for entry in entries if not math.isnan(entry[1])]
    top = max(entry[1] for entry in valid)
    return [entry for entry in valid if entry[1] == top]


def check_cell(runner, job, rows):
    selection = json.loads((job / "selection.json").read_bytes())
    search = job / "search" / selection["search"]
    summary = runner.read_search_summary(search)
    results = {t: runner.read_trial(search, t, 0, len(FOLDS)) for t in summary["successful_trial_numbers"]}
    copies, identical, compared = Counter(), 0, 0
    with_choice, published_low, published_high, local_low, local_high = [], [], [], [], []
    published_tied_folds = local_tied_folds = 0
    for fold in FOLDS:
        fold_rows = rows[fold]
        counts = Counter(source for source, _, _ in fold_rows)
        copies[max(counts.values())] += 1
        first_copy = {}
        for source, val, test in fold_rows:
            first_copy.setdefault(source, (val, test))
        for trial, result in results.items():
            published = first_copy.get(trial_source(trial))
            if published is None:
                continue
            compared += 1
            local_val = result["scorers"]["val"]["Accuracy"][fold]
            local_test = result["scorers"]["test"]["Accuracy"][fold]
            identical += abs(local_val - published[0]) < TOLERANCE and abs(local_test - published[1]) < TOLERANCE
        published_tied = ties(fold_rows)
        chosen = source_trial(published_tied[0][0])
        with_choice.append(results[chosen]["scorers"]["test"]["Accuracy"][fold] if chosen in results else math.nan)
        published_low.append(min(entry[2] for entry in published_tied))
        published_high.append(max(entry[2] for entry in published_tied))
        published_tied_folds += len(published_tied) > 1
        local_tied = ties([
            (trial, r["scorers"]["val"]["Accuracy"][fold], r["scorers"]["test"]["Accuracy"][fold])
            for trial, r in sorted(results.items())
        ])
        local_low.append(min(entry[2] for entry in local_tied))
        local_high.append(max(entry[2] for entry in local_tied))
        local_tied_folds += len(local_tied) > 1
    return {
        "published_copies_per_fold": dict(sorted(copies.items())),
        "identical_trials": identical,
        "compared_trials": compared,
        "local_with_published_choice": mean(with_choice),
        "published_tie_range": [mean(published_low), mean(published_high)],
        "published_tied_folds": published_tied_folds,
        "local_tie_range": [mean(local_low), mean(local_high)],
        "local_tied_folds": local_tied_folds,
    }


def markdown(rows):
    def f(x):
        return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.4f}"

    lines = [
        "# Checks of the cells above the threshold", "",
        "Generated by [`check_above_threshold.py`](../../scripts/analysis/check_above_threshold.py).",
        "Accuracy is mean test accuracy over the 10 official folds. \"Copies\" is the largest number",
        "of times one hyperparameter source appears in a fold of the published file; more than 1 means",
        "the file holds several runs and the reference selects over all of them. \"Identical trials\"",
        "counts local (trial, fold) results equal to the first published copy on both validation and",
        "test accuracy. \"With published choice\" takes, on every fold, the local result of the trial",
        "the published reference selected.", "",
        "| Task | Model | Reference | Local | Copies | Identical trials | With published choice | Published tie range | Local tie range |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for r in rows:
        c = r["checks"]
        copies = max(int(k) for k in c["published_copies_per_fold"])
        lines.append(
            f"| {r['task_id']} | {r['model']} | {f(r['reference'])} | {f(r['local'])} | {copies} | "
            f"{c['identical_trials']} / {c['compared_trials']} | {f(c['local_with_published_choice'])} | "
            f"{f(c['published_tie_range'][0])} – {f(c['published_tie_range'][1])} ({c['published_tied_folds']} tied folds) | "
            f"{f(c['local_tie_range'][0])} – {f(c['local_tie_range'][1])} ({c['local_tied_folds']} tied folds) |"
        )
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", type=Path, help="Author's metadataset_clean.csv")
    parser.add_argument("--comparison", type=Path, default=ROOT / "results/comparison/comparison.json")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        if sha256(args.csv) != CSV_SHA256:
            raise ValueError("the CSV differs from the audited artifact")
        comparison = json.loads(args.comparison.read_bytes())
        above = [c for c in comparison["cells"] if c["status"].startswith("above threshold")]
        jobs = {}
        for run in comparison["runs"]:
            for dataset, model in run["jobs"]:
                jobs[(int(dataset.rsplit("__", 1)[1]), model)] = Path(run["directory"]) / model / dataset
        sys.path.insert(0, str(ROOT / "configs"))
        import run_experiment as runner

        published = published_rows(args.csv, {(c["task_id"], c["model"]) for c in above})
        rows = []
        for c in above:
            key = (c["task_id"], c["model"])
            checks = check_cell(runner, jobs[key], {fold: published[(*key, fold)] for fold in FOLDS})
            rows.append({
                "task_id": key[0], "model": key[1], "status": c["status"],
                "reference": c["accuracy"]["reference"], "local": c["accuracy"]["search"], "checks": checks,
            })
        write_bytes(args.output_dir / "above-threshold-checks.json",
                    (json.dumps(rows, indent=2, allow_nan=False) + "\n").encode("utf-8"))
        write_bytes(args.output_dir / "above-threshold-checks.md", markdown(rows).encode("utf-8"))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"check_above_threshold: {exc}\n")
    print(markdown(rows))


if __name__ == "__main__":
    main()
