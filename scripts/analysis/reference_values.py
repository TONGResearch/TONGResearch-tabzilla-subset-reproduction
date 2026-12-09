"""Select per-fold reference values from the audited TabZilla results CSV."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean
import subprocess
import sys

SCRIPTS = Path(__file__).resolve().parents[1]
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
from audit.recompute_table23 import num, sha256
from data.select_tasks import FOLD_SUFFIX, FOLDS, MODELS, TABPFN, TASK_SUFFIX, write_bytes


CSV_SHA256 = "2311f47ec82d9b49aa0026e907faaf3802f3d5063183709eae5a613a78df5f08"
RULE = "docs/comparison-rule.md"
METRICS = {"accuracy": "Accuracy", "log_loss": "Log Loss"}
REQUIRED_COLUMNS = {
    "target_type", "dataset_name", "dataset_fold_id", "alg_name", "hparam_source",
    *(f"{name}__{split}" for name in METRICS.values() for split in ("val", "test")),
}


def committed_rule_sha256(root):
    try:
        blob = subprocess.check_output(
            ["git", "-C", str(root), "show", f"HEAD:{RULE}"], stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError as exc:
        raise ValueError(f"Commit the author-approved {RULE} before reading the published CSV.") from exc
    committed = blob.decode("utf-8").replace("\r\n", "\n")
    if (root / RULE).read_text(encoding="utf-8") != committed:
        raise ValueError(f"The working {RULE} differs from the committed rule.")
    status = next((line for line in committed.splitlines() if line.startswith("Status:")), "")
    status = status.removeprefix("Status:").strip(" *").lower()
    if "not yet adopted" in status or status.startswith("proposed"):
        raise ValueError(f"The committed {RULE} still marks the rule as proposed.")
    return hashlib.sha256(blob).hexdigest()


def manifest_pairs(manifest):
    selected = manifest["selected_task_ids"]
    secondary = manifest["separate_tabpfn_task_ids"]
    models = tuple(manifest["comparison_models"])
    if manifest["status"] != "selection_available" or not selected or set(models) != set(MODELS):
        raise ValueError("Expected the approved manifest and its five primary models.")
    if len(models) != len(MODELS) or len(set(selected)) != len(selected):
        raise ValueError("Manifest repeats tasks or models.")
    if len(set(secondary)) != len(secondary) or set(secondary) - set(selected):
        raise ValueError("Invalid TabPFN task list in the manifest.")
    return [(task, model) for task in selected for model in models] + [
        (task, TABPFN) for task in secondary
    ]


def selected_trials(csv_path, pairs):
    allowed = set(pairs)
    labels = {}
    winners = {metric: {} for metric in METRICS}
    with csv_path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or any(reader.fieldnames.count(name) != 1 for name in REQUIRED_COLUMNS):
            raise ValueError("The published CSV is missing or repeats a required column.")
        for row_number, row in enumerate(reader, start=1):
            if row["target_type"] not in ("binary", "classification"):
                continue
            dataset = row["dataset_name"]
            task_match = TASK_SUFFIX.fullmatch(dataset)
            model = row["alg_name"]
            if not task_match or (task := int(task_match[1]), model) not in allowed:
                continue
            if labels.setdefault(task, dataset) != dataset:
                raise ValueError(f"Published CSV contains multiple dataset labels for task {task}.")
            fold_match = FOLD_SUFFIX.fullmatch(row["dataset_fold_id"])
            if not fold_match or fold_match[1] != dataset or (fold := int(fold_match[2])) not in FOLDS:
                raise ValueError(f"Invalid fold label in CSV record {row_number}.")
            key = (task, model, fold)
            for metric, label in METRICS.items():
                val = num(row[f"{label}__val"])
                if math.isnan(val):
                    continue
                best = winners[metric].get(key)
                # Strict comparison preserves the first CSV row on ties.
                improves = best is None or (
                    val > best["validation"] if metric == "accuracy" else val < best["validation"]
                )
                if improves:
                    test = num(row[f"{label}__test"])
                    winners[metric][key] = {
                        "dataset_name": dataset, "hparam_source": row["hparam_source"],
                        "csv_record": row_number, "validation": val,
                        "test": test if math.isfinite(test) else None,
                    }
    return winners


def summarize_cells(pairs, winners):
    cells = []
    for task, model in pairs:
        cell = {"task_id": task, "model": model}
        for metric in METRICS:
            folds = []
            for fold in FOLDS:
                selected = winners[metric].get((task, model, fold))
                if selected is not None and not math.isfinite(selected["validation"]):
                    selected = selected | {"validation": None}
                folds.append({"fold": fold, "selected": selected})
            tests = [
                row["selected"]["test"] for row in folds
                if row["selected"] is not None and row["selected"]["test"] is not None
            ]
            cell[metric] = {
                "reference_mean": mean(tests) if len(tests) == len(FOLDS) else None,
                "valid_test_folds": len(tests),
                "folds": folds,
            }
        cells.append(cell)
    return cells


def markdown(report):
    def value(number):
        return "—" if number is None else f"{number:.17g}"

    def source(row):
        return "—" if row is None else row["hparam_source"].replace("|", "\\|")

    lines = [
        "# Published reference values", "",
        "Each fold uses the first CSV row attaining the best validation metric.",
        "The mean is reported for cells with test values on all ten folds.", "",
        f"Published CSV SHA-256 `{report['csv_sha256']}`", "",
        f"Task manifest SHA-256 `{report['manifest_sha256']}`", "",
        f"Committed comparison rule SHA-256 `{report['comparison_rule_sha256']}`", "",
    ]
    for secondary, title in ((False, "Primary model means"), (True, "TabPFN means")):
        lines.extend([
            f"## {title}", "",
            "| Task | Model | Accuracy folds | Test accuracy | Log loss folds | Test log loss |",
            "| ---: | --- | ---: | ---: | ---: | ---: |",
        ])
        for cell in report["cells"]:
            if (cell["model"] == TABPFN) != secondary:
                continue
            accuracy, loss = cell["accuracy"], cell["log_loss"]
            lines.append(
                f"| {cell['task_id']} | {cell['model']} | {accuracy['valid_test_folds']} | "
                f"{value(accuracy['reference_mean'])} | {loss['valid_test_folds']} | "
                f"{value(loss['reference_mean'])} |"
            )
        lines.append("")
    lines.extend([
        "## Fold selections", "",
        "| Task | Model | Fold | Accuracy trial | Test accuracy | Log loss trial | Test log loss |",
        "| ---: | --- | ---: | --- | ---: | --- | ---: |",
    ])
    for cell in report["cells"]:
        for accuracy, loss in zip(cell["accuracy"]["folds"], cell["log_loss"]["folds"]):
            a, b = accuracy["selected"], loss["selected"]
            lines.append(
                f"| {cell['task_id']} | {cell['model']} | {accuracy['fold']} | "
                f"{source(a)} | {value(a['test'] if a else None)} | "
                f"{source(b)} | {value(b['test'] if b else None)} |"
            )
    return "\n".join([*lines, ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="Author's metadataset_clean.csv")
    parser.add_argument("--manifest", type=Path, default=ROOT / "docs/data/task-manifest.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "docs/data")
    args = parser.parse_args()
    try:
        rule_hash = committed_rule_sha256(ROOT)
        csv_hash = sha256(args.csv)
        if csv_hash != CSV_SHA256:
            raise ValueError(f"Published CSV SHA-256 differs from the audited artifact: {csv_hash}")
        manifest = args.manifest.read_bytes()
        pairs = manifest_pairs(json.loads(manifest))
        report = {
            "csv_sha256": csv_hash,
            "manifest_sha256": hashlib.sha256(manifest).hexdigest(),
            "comparison_rule_sha256": rule_hash,
            "cells": summarize_cells(pairs, selected_trials(args.csv, pairs)),
        }
        payload = json.dumps(report, indent=2, allow_nan=False) + "\n"
        write_bytes(args.output_dir / "reference-values.json", payload.encode("utf-8"))
        write_bytes(args.output_dir / "reference-values.md", markdown(report).encode("utf-8"))
    except (OSError, ValueError, KeyError, csv.Error) as exc:
        parser.exit(1, f"reference_values: {exc}\n")
    print(f"Wrote {len(pairs)} published reference cells to {args.output_dir}")


if __name__ == "__main__":
    main()
