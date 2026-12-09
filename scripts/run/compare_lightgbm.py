"""Compare validation-selected LightGBM searches and seed replays across two smoke runs.

Fold metrics are compared exactly. Multithreaded CPU training can yield small
floating-point differences. Any difference is a reproducibility observation.
"""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path


REPLAY_SEEDS = (1, 2)
RESULT_ERRORS = (OSError, KeyError, TypeError, ValueError)


def read_replays(runner, path, selection, folds):
    errors = []
    if selection["replay_training_seeds"] != list(REPLAY_SEEDS):
        errors.append(f"Expected replay seeds {list(REPLAY_SEEDS)} in selection.json.")
    recorded = [(row["fold"], row["trial_number"]) for row in selection["folds"]]
    expected = [(row["fold"], row["trial_number"]) for row in folds]
    if recorded != expected:
        errors.append("Recorded replay selections differ from the validation winners.")

    replays = {str(seed): [] for seed in REPLAY_SEEDS}
    for seed in REPLAY_SEEDS:
        for fold, trial in expected:
            stage = path / f"seed-{seed}" / f"fold-{fold:02d}"
            completed = sorted(stage.glob("attempt-*/complete"))
            if not completed:
                errors.append(f"Seed {seed}, fold {fold} has no completed replay.")
                continue
            try:
                result = runner.read_trial(completed[-1].parent, trial, selection["hparam_seed"], 1)
                recorded_seed = result["experiemnt_args"]["training_seed"]
                if type(recorded_seed) is not int or recorded_seed != seed:
                    raise ValueError(f"expected training seed {seed}, found {recorded_seed!r}")
            except RESULT_ERRORS as exc:
                errors.append(f"Seed {seed}, fold {fold}: {exc}")
                continue
            replays[str(seed)].append({
                "fold": fold,
                "trial_number": trial,
                "hparam_source": result["hparam_source"],
                "training_seed": recorded_seed,
                "scores": {"test_Accuracy": result["scorers"]["test"]["Accuracy"][0]},
            })
    return replays, errors


def read_search(runner, path):
    selection = json.loads((path / "selection.json").read_text())
    if selection["hparam_seed"] != 0:
        raise ValueError(f"Expected hparam_seed=0 in {path / 'selection.json'}.")
    directory = path / "search" / selection["search"]
    summary = runner.read_search_summary(directory)
    trials = {
        trial: runner.read_trial(directory, trial, selection["hparam_seed"], runner.FOLDS)
        for trial in summary["successful_trial_numbers"]
    }
    folds = []
    if trials:
        for fold, trial in enumerate(runner.select_folds(trials)):
            result = trials[trial]
            scores = {
                f"{split}_{metric}": result["scorers"][split][metric][fold]
                for split in ("val", "test")
                for metric in ("Accuracy", "Log Loss")
            }
            folds.append({"fold": fold, "trial_number": trial, "scores": scores})
    replays, errors = read_replays(runner, path, selection, folds)
    return {
        "search_summary": summary, "validation_selected_folds": folds,
        "replays": replays, "errors": errors,
    }


def largest_metric_difference(first, second):
    second_by_fold = {row["fold"]: row for row in second}
    largest = None
    for row in first:
        other = second_by_fold.get(row["fold"])
        if other is None:
            continue
        for metric, value in row["scores"].items():
            other_value = other["scores"][metric]
            difference = abs(value - other_value)
            if largest is None or difference > largest["absolute_difference"]:
                largest = {
                    "fold": row["fold"],
                    "metric": metric,
                    "first": value,
                    "second": other_value,
                    "absolute_difference": difference,
                }
    return largest


def compare_replays(runs, fold_count):
    comparisons = {}
    for seed in map(str, REPLAY_SEEDS):
        first, second = (
            {row["fold"]: row for row in run["replays"].get(seed, [])}
            for run in runs.values()
        )
        common = sorted(first.keys() & second.keys())
        different_trials = [fold for fold in common if first[fold]["trial_number"] != second[fold]["trial_number"]]
        comparable = [fold for fold in common if first[fold]["trial_number"] == second[fold]["trial_number"]]
        differences = [fold for fold in comparable if first[fold]["scores"] != second[fold]["scores"]]
        comparisons[seed] = {
            "complete": len(common) == fold_count,
            "compared_folds": comparable,
            "different_trial_folds": different_trials,
            "different_test_accuracy_folds": differences,
            "exact_test_accuracy_match": not differences if len(comparable) == fold_count else None,
            "largest_test_accuracy_difference": largest_metric_difference(
                [first[fold] for fold in comparable], [second[fold] for fold in comparable],
            ),
        }
    return comparisons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("dataset")
    args = parser.parse_args()

    script = args.scratch / "repo/configs/run_experiment.py"
    spec = spec_from_file_location("smoke_runner", script)
    runner = module_from_spec(spec)
    spec.loader.exec_module(runner)
    runs = {}
    for run_id in ("first", "second"):
        path = args.scratch / "data/runs" / run_id / "LightGBM" / args.dataset
        try:
            runs[run_id] = read_search(runner, path)
        except RESULT_ERRORS as exc:
            runs[run_id] = {
                "search_summary": {}, "validation_selected_folds": [],
                "replays": {}, "errors": [str(exc)],
            }
    first, second = (run["validation_selected_folds"] for run in runs.values())
    attempted_30 = all(run["search_summary"].get("attempted_trials") == 30 for run in runs.values())
    search_matched = len(first) == runner.FOLDS and first == second
    largest = largest_metric_difference(first, second)
    replays = compare_replays(runs, runner.FOLDS)
    replays_matched = all(comparison["exact_test_accuracy_match"] is True for comparison in replays.values())
    report = args.scratch / "comparison.json"
    runner.write_json(report, {
        "both_searches_attempted_30_trials": attempted_30,
        "selected_trials_and_fold_metrics_match": search_matched,
        "largest_metric_difference": largest,
        "replay_comparison_by_seed": replays,
        "runs": runs,
    })
    print(f"Smoke comparison: {report}")
    for run_id, run in runs.items():
        for error in run["errors"]:
            print(f"{run_id}: {error}")
    for seed, comparison in replays.items():
        matched = comparison["exact_test_accuracy_match"]
        print(
            f"Seed {seed}: compared {len(comparison['compared_folds'])}/{runner.FOLDS} folds, "
            f"exact test accuracy match={matched}"
        )
        difference = comparison["largest_test_accuracy_difference"]
        if comparison["different_test_accuracy_folds"]:
            print(
                f"Seed {seed} largest test accuracy difference on fold {difference['fold']}: "
                f"{difference['first']!r} vs {difference['second']!r} "
                f"(absolute difference {difference['absolute_difference']!r})"
            )
    if not search_matched and largest is not None:
        print(
            f"Largest metric difference on fold {largest['fold']} for {largest['metric']}: "
            f"{largest['first']!r} vs {largest['second']!r} "
            f"(absolute difference {largest['absolute_difference']!r})"
        )
    if not attempted_30 or not search_matched or not replays_matched or any(run["errors"] for run in runs.values()):
        raise SystemExit("Check the comparison for incomplete runs or differing search and replay results.")


if __name__ == "__main__":
    main()
