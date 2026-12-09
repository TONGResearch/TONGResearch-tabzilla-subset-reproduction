"""Build Stage 8 comparison tables from the published references and formal run artifacts."""

import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
from statistics import mean, median, stdev
import sys

from reference_values import FOLDS, ROOT, TABPFN, committed_rule_sha256, sha256, write_bytes


def load_jobs(run_dirs, manifest_hash):
    jobs = {}
    inputs = []
    for directory in run_dirs:
        provenance = json.loads((directory / "run.json").read_bytes())
        if provenance["manifest_sha256"] != manifest_hash:
            raise ValueError(f"Run manifest differs from the reference manifest: {directory}")
        if inputs and provenance["split_report_sha256"] != inputs[0]["split_report_sha256"]:
            raise ValueError(f"Run split report differs from the other batches: {directory}")
        inputs.append({"directory": str(directory), **provenance})
        for dataset, model in provenance["jobs"]:
            expected_seeds = [] if model == TABPFN else [1, 2]
            if provenance["search_training_seed"] is not None or provenance["replay_training_seeds"] != expected_seeds:
                raise ValueError(f"Unexpected training seed protocol: {directory}, {model}")
            key = int(dataset.rsplit("__", 1)[1]), model
            if key in jobs:
                raise ValueError(f"Multiple runs provide the same task and model: {key}")
            jobs[key] = directory / model / dataset
    return jobs, inputs


def read_local(runner, job):
    if job is None or not (job / "selection.json").is_file():
        return {"accuracy": [], "log_loss": [], "replays": {}, "evidence": str(job) if job else None, "ran": job is not None}
    selection_path = job / "selection.json"
    selection = json.loads(selection_path.read_bytes())
    if selection["hparam_seed"] != 0:
        raise ValueError(f"Expected hparam_seed=0 in {selection_path}")
    search = job / "search" / selection["search"]
    summary = runner.read_search_summary(search)
    results = {
        trial: runner.read_trial(search, trial, 0, len(FOLDS))
        for trial in summary["successful_trial_numbers"]
    }
    local = {
        "accuracy": [], "log_loss": [], "replays": {},
        "evidence": str(selection_path), "search_summary": summary, "ran": True,
    }
    if not results:
        return local
    candidates = sorted(results)
    accuracy_winners = runner.select_folds(results)
    recorded = selection["folds"]
    if selection["replay_training_seeds"] and [
        (row["fold"], row["trial_number"]) for row in recorded
    ] != list(enumerate(accuracy_winners)):
        raise ValueError(f"Recorded selection differs from the trial results: {selection_path}")
    for fold, winner in enumerate(accuracy_winners):
        scores = results[winner]["scorers"]
        best = scores["val"]["Accuracy"][fold]
        local["accuracy"].append({
            "fold": fold, "trial": winner, "test": scores["test"]["Accuracy"][fold],
            "tied_trials": sum(results[trial]["scorers"]["val"]["Accuracy"][fold] == best for trial in candidates),
        })
        loss_winner = min(candidates, key=lambda trial: results[trial]["scorers"]["val"]["Log Loss"][fold])
        local["log_loss"].append({
            "fold": fold, "trial": loss_winner,
            "test": results[loss_winner]["scorers"]["test"]["Log Loss"][fold],
        })
    for seed in selection["replay_training_seeds"]:
        rows = []
        for fold, trial in enumerate(accuracy_winners):
            stage = job / f"seed-{seed}" / f"fold-{fold:02d}"
            completed = sorted(stage.glob("attempt-*/complete"))
            if not completed:
                continue
            replay = runner.read_trial(completed[-1].parent, trial, 0, 1)
            if replay["experiemnt_args"]["training_seed"] != seed:
                raise ValueError(f"Replay seed differs from its directory: {completed[-1].parent}")
            rows.append({"fold": fold, "test": replay["scorers"]["test"]["Accuracy"][0]})
        local["replays"][str(seed)] = rows
    return local


def fold_mean(folds):
    return mean(row["test"] for row in folds) if len(folds) == len(FOLDS) else None


def difference(published, reproduced, guard):
    if published is None or reproduced is None:
        return {"absolute": None, "relative": None}
    reference = Decimal(str(published))
    delta = Decimal(str(reproduced)) - reference
    return {"absolute": float(delta), "relative": float(delta / reference) if reference >= guard else None}


def compare_cell(reference, local, explanation):
    r = reference["accuracy"]["reference_mean"]
    p = fold_mean(local["accuracy"])
    delta = difference(r, p, Decimal("0.05"))
    # A cell no formal run has covered yet is "not run"; a cell whose run left fewer than
    # ten usable folds is "incomplete", as the comparison rule sets.
    status = "not comparable" if r is None else ("incomplete" if local["ran"] else "not run")
    if delta["absolute"] is not None:
        if delta["relative"] is None:
            match = abs(delta["absolute"]) <= 0.01
        else:
            match = abs(delta["relative"]) <= 0.02
        status = "match" if match else ("above threshold (explained)" if explanation else "above threshold (unexplained)")
    p1, p2 = (fold_mean(local["replays"].get(str(seed), [])) for seed in (1, 2))
    loss_r = reference["log_loss"]["reference_mean"]
    loss_p = fold_mean(local["log_loss"])
    return {
        "task_id": reference["task_id"],
        "model": reference["model"],
        "status": status,
        "accuracy": {
            "reference": r, "search": p, "seed_1": p1, "seed_2": p2, **delta,
            "fold_spread": stdev(row["test"] for row in local["accuracy"]) if p is not None else None,
            "seed_spread": stdev([p, p1, p2]) if all(value is not None for value in (p, p1, p2)) else None,
            # True when both replays give exactly the search result on every fold, as for a
            # model whose training does not depend on the seed.
            "seed_invariant": all(
                len(local["replays"].get(str(seed), [])) == len(FOLDS)
                and [row["test"] for row in local["replays"][str(seed)]] == [row["test"] for row in local["accuracy"]]
                for seed in (1, 2)
            ) if p is not None else None,
            "folds_with_ties": sum(row["tied_trials"] > 1 for row in local["accuracy"]),
        },
        "log_loss": {"reference": loss_r, "search": loss_p, **difference(loss_r, loss_p, Decimal("0.1"))},
        "explanation": explanation,
        "local": local,
    }


def build_report(reference, jobs, explanations, runner):
    cells = []
    for cell in reference["cells"]:
        key = cell["task_id"], cell["model"]
        cells.append(compare_cell(cell, read_local(runner, jobs.get(key)), explanations.get(key)))
    primary = [cell for cell in cells if cell["model"] != TABPFN]
    deltas = [abs(cell["accuracy"]["relative"]) for cell in primary if cell["accuracy"]["relative"] is not None]
    return {
        "primary_counts": dict(Counter(cell["status"] for cell in primary)),
        "median_absolute_relative_accuracy_difference": median(deltas) if deltas else None,
        "maximum_absolute_relative_accuracy_difference": max(deltas) if deltas else None,
        "cells": cells,
    }


def markdown(report):
    def fmt(value, scale=1):
        return "—" if value is None else f"{value * scale:.9g}"

    lines = [
        "# TabZilla comparison",
        "",
        "Accuracy compares the search result with the published reference. Spreads use sample",
        "standard deviations, and the search result also supplies the selected configurations.",
        "",
        f"Reference values SHA-256 `{report['reference_sha256']}`",
        "",
        f"Committed comparison rule SHA-256 `{report['comparison_rule_sha256']}`",
        "",
        "## Primary accuracy summary", "",
    ]
    for label in ("match", "above threshold (explained)", "above threshold (unexplained)", "incomplete", "not run", "not comparable"):
        lines.append(f"- {label.capitalize()} — {report['primary_counts'].get(label, 0)}")
    for field, label in (
        ("median_absolute_relative_accuracy_difference", "Median"),
        ("maximum_absolute_relative_accuracy_difference", "Maximum"),
    ):
        lines.append(f"- {label} absolute relative difference (%) — {fmt(report[field], 100)}")
    for secondary, heading in ((False, "Primary models"), (True, "TabPFN")):
        lines.extend([
            "", f"## {heading}", "",
            "| Task | Model | R | P | P1 | P2 | Δ (pp) | δ (%) | Fold SD (pp) | Seed SD (pp) | Tied folds | Status |",
            "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        ])
        for cell in report["cells"]:
            if (cell["model"] == TABPFN) != secondary:
                continue
            a = cell["accuracy"]
            lines.append(
                f"| {cell['task_id']} | {cell['model']} | {fmt(a['reference'])} | {fmt(a['search'])} | "
                f"{fmt(a['seed_1'])} | {fmt(a['seed_2'])} | {fmt(a['absolute'], 100)} | "
                f"{fmt(a['relative'], 100)} | {fmt(a['fold_spread'], 100)} | "
                f"{'0 (seed-invariant)' if a['seed_invariant'] else fmt(a['seed_spread'], 100)} | "
                f"{a['folds_with_ties']} | {cell['status']} |"
            )
    lines.extend([
        "", "## Secondary log loss", "",
        "| Task | Model | R | P | Δ | δ (%) |",
        "| ---: | --- | ---: | ---: | ---: | ---: |",
    ])
    for cell in report["cells"]:
        loss = cell["log_loss"]
        lines.append(
            f"| {cell['task_id']} | {cell['model']} | {fmt(loss['reference'])} | "
            f"{fmt(loss['search'])} | {fmt(loss['absolute'])} | {fmt(loss['relative'], 100)} |"
        )
    lines.extend(["", "## Evidence for above-threshold accuracy differences", ""])
    for cell in report["cells"]:
        if cell["status"].startswith("above threshold"):
            explanation = cell["explanation"]
            details = f"{explanation['explanation']} ({', '.join(explanation['evidence'])})" if explanation else "Unexplained."
            lines.append(f"- Task {cell['task_id']}, {cell['model']} — {details}")
    return "\n".join([*lines, ""])


def read_explanations(path):
    entries = json.loads(path.read_bytes()) if path else []
    explanations = {}
    for entry in entries:
        key = entry["task_id"], entry["model"]
        evidence = entry["evidence"]
        if key in explanations or not entry["explanation"].strip() or not isinstance(evidence, list) or not evidence:
            raise ValueError(f"Expected one explanation with evidence for {key}")
        if not all(isinstance(item, str) and item.strip() for item in evidence):
            raise ValueError(f"Evidence entries must be nonempty references for {key}")
        explanations[key] = entry
    return explanations


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path, help="Formal run directories containing run.json")
    parser.add_argument("--reference", type=Path, default=ROOT / "docs/data/reference-values.json")
    parser.add_argument("--explanations", type=Path, help="Optional author-reviewed explanation records in JSON")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        reference = json.loads(args.reference.read_bytes())
        rule_hash = committed_rule_sha256(ROOT)
        if rule_hash != reference["comparison_rule_sha256"]:
            raise ValueError("Reference values were generated with a different comparison rule.")
        jobs, inputs = load_jobs([path.resolve() for path in args.runs], reference["manifest_sha256"])
        sys.path.insert(0, str(ROOT / "configs"))
        import run_experiment as runner

        report = build_report(reference, jobs, read_explanations(args.explanations), runner)
        report.update(reference_sha256=sha256(args.reference), comparison_rule_sha256=rule_hash, runs=inputs)
        payload = json.dumps(report, indent=2, allow_nan=False) + "\n"
        write_bytes(args.output_dir / "comparison.json", payload.encode("utf-8"))
        write_bytes(args.output_dir / "comparison.md", markdown(report).encode("utf-8"))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"build_tables: {exc}\n")
    print(f"Wrote comparison tables to {args.output_dir}")


if __name__ == "__main__":
    main()
