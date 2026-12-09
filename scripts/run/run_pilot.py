"""Measure a small TabZilla trial batch and estimate primary-grid wall time."""

import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TASKS = (3896, 45, 10)
FOLDS = 10
OOM = re.compile(r"out of memory|CUBLAS_STATUS_ALLOC_FAILED|cannot allocate memory", re.IGNORECASE)


def plan_jobs(manifest, task_ids, models):
    selected = manifest["selected_task_ids"]
    primary_models = manifest["comparison_models"]
    if len(set(task_ids)) != len(task_ids) or set(task_ids) - set(selected):
        raise ValueError("Pilot task IDs must be distinct members of the formal manifest.")
    if len(set(models)) != len(models) or set(models) - set(primary_models):
        raise ValueError("Pilot models must be distinct primary models in the formal manifest.")
    rows = {row["task_id"]: row for row in manifest["tasks"]}
    return [
        {
            "task_id": task, "model": model, "rows": rows[task]["NumberOfInstances"],
            "dataset": f"openml__{rows[task]['dataset_name']}__{task}",
        }
        for task in task_ids
        for model in models
    ]


def gpu_sample(device):
    try:
        value = subprocess.check_output(
            [
                "nvidia-smi", "-i", str(device), "--query-gpu=memory.used",
                "--format=csv,noheader,nounits",
            ],
            text=True, stderr=subprocess.DEVNULL, timeout=2,
        )
        return int(value.strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def measure(command, log_path, device):
    baseline = gpu_sample(device)
    samples = []
    failed_samples = 0
    with log_path.open("xb") as log:
        start = time.monotonic()
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
        next_sample = start
        try:
            while True:
                pid, status, usage = os.wait4(process.pid, os.WNOHANG)
                if pid:
                    process.returncode = os.waitstatus_to_exitcode(status)
                    break
                now = time.monotonic()
                if now >= next_sample:
                    memory = gpu_sample(device)
                    if memory is None:
                        failed_samples += 1
                    else:
                        samples.append({"seconds": now - start, "memory_mib": memory})
                    next_sample = now + 1
                time.sleep(min(0.1, max(0, next_sample - time.monotonic())))
        except BaseException:
            process.terminate()
            process.wait()
            raise
    return {
        "exit_code": process.returncode,
        "wall_seconds": time.monotonic() - start,
        "peak_rss_kib": usage.ru_maxrss,
        "gpu_baseline_mib": baseline,
        "gpu_peak_sample_mib": max((sample["memory_mib"] for sample in samples), default=None),
        "gpu_failed_samples": failed_samples,
        "gpu_samples": samples,
    }


def read_job_results(run_dir, log_path, trials):
    attempt = run_dir / "search/attempt-001"
    summary_path = attempt / "search_summary.json"
    summary = json.loads(summary_path.read_bytes()) if summary_path.is_file() else None
    timing = []
    for path in sorted(attempt.glob("*_results.json")):
        try:
            result = json.loads(path.read_bytes())
        except json.JSONDecodeError:
            continue  # The subprocess may have stopped midway through the write.
        phases = result["timers"]
        for fold, train_time in enumerate(phases.get("train", [])):
            timing.append({
                "trial": result["trial_number"], "fold": fold, "train_seconds": train_time,
                "train_eval_seconds": phases["train-eval"][fold],
                "validation_seconds": phases["val"][fold], "test_seconds": phases["test"][fold],
            })
    logs = [log_path, attempt / "console.log", *attempt.glob("*_failure.json")]
    oom = any(OOM.search(path.read_text(errors="replace")) for path in logs if path.is_file())
    complete = summary is not None and summary["completed_trials"] == trials
    return {"complete": complete, "oom_detected": oom, "summary": summary, "fold_timings": timing}


def trial_timing_summary(execution, wall_seconds):
    by_trial = {}
    for row in execution["fold_timings"]:
        by_trial.setdefault(row["trial"], []).append(row)
    totals = []
    for trial, rows in sorted(by_trial.items()):
        if sorted(row["fold"] for row in rows) != list(range(FOLDS)):
            continue
        durations = [
            row[phase] for row in rows
            for phase in ("train_seconds", "train_eval_seconds", "validation_seconds", "test_seconds")
        ]
        if all(math.isfinite(value) and value >= 0 for value in durations):
            totals.append({"trial": trial, "seconds": math.fsum(durations)})
    seconds = [trial["seconds"] for trial in totals]
    total = math.fsum(seconds)
    fully_timed = execution["complete"] and (
        {trial["trial"] for trial in totals} == set(execution["summary"]["successful_trial_numbers"])
    )
    return {
        "trial_timings": totals,
        "timed_trials_total_seconds": total,
        "min_trial_seconds": min(seconds, default=None),
        "max_trial_seconds": max(seconds, default=None),
        "mean_trial_seconds": total / len(seconds) if seconds else None,
        "fixed_overhead_seconds": wall_seconds - total if fully_timed and total <= wall_seconds else None,
    }


def interpolate(points, rows):
    points = sorted(points)
    if not points or not points[0][0] <= rows <= points[-1][0]:
        return None
    upper = next(index for index, point in enumerate(points) if point[0] >= rows)
    hi_rows, hi_seconds = points[upper]
    if hi_rows == rows:
        return hi_seconds
    lo_rows, lo_seconds = points[upper - 1]
    return lo_seconds + (hi_seconds - lo_seconds) * (rows - lo_rows) / (hi_rows - lo_rows)


def estimate_grid(manifest, measured, trials, search_trials, replay_count):
    grid = plan_jobs(manifest, manifest["selected_task_ids"], manifest["comparison_models"])
    equivalent_trials = search_trials + replay_count
    samples = {}
    upper_samples = {}
    for job in measured:
        if job["complete"] and job["exit_code"] == 0:
            model, rows = job["model"], job["rows"]
            upper_samples.setdefault(model, []).append(
                (rows, equivalent_trials * job["wall_seconds"] / trials)
            )
            overhead, mean_trial = job.get("fixed_overhead_seconds"), job.get("mean_trial_seconds")
            if overhead is not None and mean_trial is not None:
                samples.setdefault(model, []).append((rows, overhead + equivalent_trials * mean_trial))
    incomplete = {
        (job["task_id"], job["model"]) for job in measured
        if not job["complete"] or job["exit_code"] != 0
    }
    for job in grid:
        task, model, rows = job["task_id"], job["model"], job["rows"]
        usable = (task, model) not in incomplete
        job["estimated_seconds"] = interpolate(samples.get(model, []), rows) if usable else None
        job["upper_bound_seconds"] = interpolate(upper_samples.get(model, []), rows) if usable else None
    available = [job["estimated_seconds"] for job in grid if job["estimated_seconds"] is not None]
    upper_bounds = [job["upper_bound_seconds"] for job in grid if job["upper_bound_seconds"] is not None]
    return {
        "method": (
            "Sum the four timers over ten folds for each trial. Estimate fixed overhead as pilot "
            "wall time minus the timed trial total. Add that overhead once to the mean trial time "
            "scaled to the search budget and one additional ten-fold trial per replay seed. "
            "Interpolate same-model estimates by row count within the measured range. "
            "Incomplete jobs and inconsistent trial timers provide no corrected measurement."
        ),
        "upper_bound_method": (
            "Scale pilot wall time per trial to the same search and replay budget, then interpolate "
            "by model and row count. This planning upper estimate also scales fixed overhead."
        ),
        "equivalent_trials": equivalent_trials,
        "cells": grid,
        "estimated_cells": len(available),
        "estimated_cells_subtotal_seconds": sum(available),
        "full_grid_estimated_seconds": sum(available) if len(available) == len(grid) else None,
        "upper_bound_cells": len(upper_bounds),
        "upper_bound_cells_subtotal_seconds": sum(upper_bounds),
        "full_grid_upper_bound_seconds": sum(upper_bounds) if len(upper_bounds) == len(grid) else None,
    }


def execute(args, jobs, manifest, manifest_path, data_root):
    import yaml

    sys.path.insert(0, str(ROOT / "configs"))
    from run_experiment import write_json

    config = yaml.safe_load((ROOT / "configs/experiments.yml").read_text(encoding="utf-8"))
    formal_search_trials = config["search"]["n_random_trials"]
    formal_replays = len(config["replay_training_seeds"])
    device = config["search"]["gpu_ids"][0]
    config["search"]["n_random_trials"] = args.trials
    config["replay_training_seeds"] = []

    directory = data_root / "pilots" / args.run_id
    directory.mkdir(parents=True)
    snapshot = directory / "repo"
    pilot_data = directory / "data"
    (snapshot / "configs").mkdir(parents=True)
    (snapshot / "docs/data").mkdir(parents=True)
    (snapshot / "configs/experiments.yml").write_text(yaml.safe_dump(config), encoding="utf-8")
    shutil.copyfile(ROOT / "configs/run_experiment.py", snapshot / "configs/run_experiment.py")
    shutil.copyfile(manifest_path, snapshot / "docs/data/task-manifest.json")
    shutil.copyfile(ROOT / "docs/data/split-hashes.md", snapshot / "docs/data/split-hashes.md")
    for name in sorted({job["dataset"] for job in jobs}):
        shutil.copytree(data_root / "datasets" / name, pilot_data / "datasets" / name)
    report = {
        "scope": "pilot resource measurement",
        "trials_per_job": args.trials,
        "gpu_index": device,
        "gpu_measurement": "Whole-device nvidia-smi memory used, sampled about once per second.",
        "jobs": [],
    }
    print(f"Pilot outputs: {directory}", flush=True)
    for job in jobs:
        run_id = f"{job['task_id']}-{job['model']}"
        command = [
            sys.executable, "-B", "-u", str(snapshot / "configs/run_experiment.py"),
            "--run-id", run_id, "--model", job["model"], "--task-id", str(job["task_id"]),
            "--upstream", str(args.upstream.resolve()), "--data-root", str(pilot_data),
        ]
        log_path = directory / f"{run_id}.log"
        print(f"Measuring {run_id}", flush=True)
        measurements = measure(command, log_path, device)
        run_dir = pilot_data / "runs" / run_id / job["model"] / job["dataset"]
        execution = read_job_results(run_dir, log_path, args.trials)
        timings = trial_timing_summary(execution, measurements["wall_seconds"])
        report["jobs"].append(job | measurements | execution | timings | {"command": command, "log": log_path.name})
        report["estimate"] = estimate_grid(
            manifest, report["jobs"], args.trials, formal_search_trials, formal_replays,
        )
        write_json(directory / "pilot-summary.json", report)
        print(
            f"{run_id} completed={execution['complete']} "
            f"exit={measurements['exit_code']} oom={execution['oom_detected']}",
            flush=True,
        )
    print(f"Pilot summary: {directory / 'pilot-summary.json'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", help="Start the pilot under a new run ID. Omit to print the plan.")
    parser.add_argument("--task-id", action="append", type=int, help="Override the default task list")
    parser.add_argument("--model", action="append", help="Override the default primary models")
    parser.add_argument("--trials", type=int, choices=range(1, 31), default=3, metavar="1-30")
    parser.add_argument("--upstream", type=Path, default=Path.home() / "src/tabzilla")
    parser.add_argument("--data-root", type=Path, default=Path.home() / "data/tabzilla-repro")
    args = parser.parse_args()
    manifest_path = ROOT / "docs/data/task-manifest.json"
    try:
        manifest = json.loads(manifest_path.read_bytes())
        jobs = plan_jobs(manifest, args.task_id or DEFAULT_TASKS, args.model or manifest["comparison_models"])
        print(f"{len(jobs)} pilot jobs, up to {len(jobs) * args.trials * FOLDS} fold fits")
        for job in jobs:
            print(f"{job['dataset']}  {job['model']}")
        if args.run_id is not None:
            home = Path.home().resolve()
            root = args.data_root.resolve()
            if sys.platform != "linux" or home == root or not root.is_relative_to(home):
                raise ValueError("Execute the pilot in Linux with data under the home directory.")
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.run_id):
                raise ValueError("Use a run ID made of letters, digits, dots, dashes or underscores.")
            if (root / "pilots").is_symlink():
                raise ValueError("The pilot output parent must be a real directory under the data root.")
            execute(args, jobs, manifest, manifest_path, root)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"run_pilot: {exc}\n")


if __name__ == "__main__":
    main()
