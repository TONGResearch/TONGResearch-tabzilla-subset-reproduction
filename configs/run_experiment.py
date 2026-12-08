"""Run the pinned TabZilla search and replay the accuracy-selected folds."""

import argparse
from contextlib import contextmanager
from copy import copy
import hashlib
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import random
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import traceback
from types import SimpleNamespace

import yaml


REPO = Path(__file__).resolve().parents[1]
FOLDS = 10
# These settings control estimator randomness and are absent from the sampled grids.
TREE_SEED_KEYS = {"XGBoost": "seed", "CatBoost": "random_seed", "LightGBM": "seed"}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_jobs(config, manifest, track, task_filter, model_filter):
    secondary = track == "tabpfn"
    models = config["secondary_models" if secondary else "models"]
    task_ids = manifest["separate_tabpfn_task_ids" if secondary else "selected_task_ids"]
    if task_filter is not None and task_filter not in task_ids:
        raise ValueError(f"Task {task_filter} is outside the {track} track.")
    if model_filter is not None and model_filter not in models:
        raise ValueError(f"Model {model_filter} is outside the {track} track.")
    rows = {row["task_id"]: row for row in manifest["tasks"]}
    return [
        (f"openml__{rows[task]['dataset_name']}__{task}", model, config["search"] | overrides)
        for task in task_ids if task_filter is None or task == task_filter
        for model, overrides in models.items() if model_filter is None or model == model_filter
    ]


def load_split_hashes(report, manifest_hash):
    lines = report.read_text(encoding="utf-8").splitlines()
    if (
        "Scope: all manifest-selected tasks" not in lines
        or f"Task manifest SHA-256: `{manifest_hash}`" not in lines
    ):
        raise ValueError(f"Split report does not cover the author manifest: {report}")
    hashes = {}
    for line in lines:
        cells = [value.strip() for value in line.strip("|").split("|")]
        if len(cells) == 5 and cells[2] in ("train", "val", "test"):
            task, fold, split, size, digest = cells
            key = (int(task), int(fold), split)
            if key in hashes:
                raise ValueError(f"Duplicate split in {report}: {key}")
            hashes[key] = (int(size), digest.strip("`"))
    return hashes


def verify_dataset(dataset, name, hashes):
    if dataset.name != name or dataset.split_source != "openml" or len(dataset.split_indeces) != FOLDS:
        raise ValueError(f"Expected ten official OpenML folds in {name}.")
    task_id = int(name.rsplit("__", 1)[1])
    for fold, parts in enumerate(dataset.split_indeces):
        for split in ("train", "val", "test"):
            indices = parts[split]
            if indices.ndim != 1 or indices.dtype.kind not in "iu":
                raise ValueError(f"Invalid index array: {name}, fold {fold}, {split}")
            data = indices.astype("<i8", copy=False).tobytes(order="C")
            actual = (len(indices), hashlib.sha256(data).hexdigest())
            if actual != hashes.get((task_id, fold, split)):
                raise ValueError(f"Dataset split differs from report: {name}, fold {fold}, {split}")


def seeded_model(model, seed, np, torch):
    if seed is None:
        return model

    class SeededModel(model):
        def __init__(self, params, args):
            # Upstream BaseModel.clone constructs this class afresh for each fold.
            random.seed(seed)
            np.random.seed(seed)
            torch.manual_seed(seed)
            params = dict(params)
            key = TREE_SEED_KEYS.get(model.__name__)
            if key is not None:
                if key in params and params[key] != seed:
                    raise ValueError(f"Training seed collides with a sampled parameter: {key}")
                params[key] = seed
            super().__init__(params, args)

    SeededModel.__name__ = model.__name__
    return SeededModel


def trial_label(trial, hparam_seed):
    return "default" if trial == 0 else f"random_{trial}_s{hparam_seed}"


def read_trial(output, trial, hparam_seed, fold_count):
    label = trial_label(trial, hparam_seed)
    path = output / f"{label}_trial{trial}_results.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    if result["hparam_source"] != label or result["trial_number"] != trial:
        raise ValueError(f"Mismatched trial identity in {path.name}")
    if result["exception"] != "None":
        reason = result["exception"].strip().splitlines()
        raise ValueError(reason[-1] if reason else f"Trial failed in {path.name}")
    for split in ("val", "test"):
        metrics = result["scorers"][split]
        for metric in ("Accuracy", "Log Loss"):
            values = metrics[metric]
            if len(values) != fold_count or not all(math.isfinite(value) for value in values):
                raise ValueError(f"Incomplete {split} {metric} in {path.name}")
    return result


def summarize_search(output, attempted, planned, hparam_seed):
    successful = []
    failed = []
    for trial in attempted:
        label = trial_label(trial, hparam_seed)
        failure = output / f"{label}_trial{trial}_failure.json"
        try:
            if failure.exists():
                error = json.loads(failure.read_text(encoding="utf-8"))
                raise ValueError(error["reason"])
            read_trial(output, trial, hparam_seed, FOLDS)
        except (FileNotFoundError, KeyError, TypeError, ValueError) as exc:
            failed.append({"trial_number": trial, "hparam_source": label, "reason": str(exc)})
        else:
            successful.append(trial)
    return {
        "planned_trials": planned,
        "attempted_trials": len(attempted),
        "unattempted_trials": planned - len(attempted),
        "completed_trials": len(successful),
        "successful_trial_numbers": successful,
        "failed_trials": failed,
    }


def select_folds(results):
    # Audit: Hyperparameter selection and Metrics. Iterate trial order and keep the
    # first local trial on ties. Only validation accuracy determines replay winners.
    candidates = sorted(results)
    return [
        max(candidates, key=lambda trial: results[trial]["scorers"]["val"]["Accuracy"][fold])
        for fold in range(FOLDS)
    ]


def write_json(path, value):
    with TemporaryDirectory(prefix=".json-", dir=path.parent) as scratch:
        temporary = Path(scratch) / path.name
        temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        temporary.replace(path)


@contextmanager
def in_directory(path):
    previous = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


@contextmanager
def log_console(path):
    # Preserve the stream objects held by native libraries such as CatBoost.
    with path.open("xb") as log:
        streams = (sys.stdout, sys.stderr)
        for stream in streams:
            stream.flush()
        descriptors = [stream.fileno() for stream in streams]
        saved = [os.dup(descriptor) for descriptor in descriptors]
        try:
            for descriptor in descriptors:
                os.dup2(log.fileno(), descriptor)
            yield
        finally:
            for stream in streams:
                stream.flush()
            for descriptor, original in zip(descriptors, saved):
                os.dup2(original, descriptor)
                os.close(original)


def run_attempt(stage, retry_failed, work, *, retry_completed=None):
    stage.mkdir(parents=True, exist_ok=True)
    attempts = sorted(stage.glob("attempt-*"))
    for attempt in reversed(attempts):
        if (attempt / "complete").is_file():
            if not retry_failed or retry_completed is None or not retry_completed(attempt):
                return attempt
    if attempts and not retry_failed:
        raise ValueError(f"Previous attempt incomplete at {stage}; use --retry-failed to retry.")
    output = stage / f"attempt-{len(attempts) + 1:03d}"
    output.mkdir()
    print(f"Running {output}", flush=True)
    with in_directory(output), log_console(output / "console.log"):
        try:
            work(output)
        except Exception:
            traceback.print_exc()
            raise
    (output / "complete").touch(exist_ok=False)
    return output


def read_search_summary(directory):
    return json.loads((directory / "search_summary.json").read_text(encoding="utf-8"))


def run_job(runtime, name, model_name, parameters, dataset, replay_seeds, output, retry_failed):
    model = runtime.get_model(model_name)

    def objective(data, seed, directory):
        args = SimpleNamespace(**parameters, training_seed=seed, output_dir=str(directory))
        return runtime.objective(
            model_handle=seeded_model(model, seed, runtime.np, runtime.torch),
            dataset=data,
            experiment_args=args,
            hparam_seed=args.hparam_seed,
            random_parameters=True,
            time_limit=args.trial_time_limit,
        )

    n_trials = parameters["n_random_trials"]
    hparam_seed = parameters["hparam_seed"]

    def search(directory):
        search_objective = objective(dataset, None, directory)

        def evaluate(trial):
            try:
                return search_objective(trial)
            except OSError:
                raise
            except Exception as exc:
                # Upstream records failures during CV. Preserve failures that
                # escape it, such as model construction errors before CV starts.
                label = trial_label(trial.number, hparam_seed)
                write_json(
                    directory / f"{label}_trial{trial.number}_failure.json",
                    {"reason": f"{type(exc).__name__}: {exc}", "traceback": traceback.format_exc()},
                )
                return None

        study = runtime.optuna.create_study(direction=search_objective.direction)
        study.optimize(
            evaluate, n_trials=n_trials, timeout=parameters["experiment_time_limit"],
            callbacks=[runtime.callback],
        )
        attempted = [trial.number for trial in study.trials]
        summary = summarize_search(directory, attempted, n_trials, hparam_seed)
        write_json(directory / "search_summary.json", summary)

    def no_completed_trials(directory):
        return read_search_summary(directory)["completed_trials"] == 0

    job_dir = output / model_name / name
    search_dir = run_attempt(
        job_dir / "search", retry_failed, search, retry_completed=no_completed_trials,
    )
    summary = read_search_summary(search_dir)
    results = {
        trial: read_trial(search_dir, trial, hparam_seed, FOLDS)
        for trial in summary["successful_trial_numbers"]
    }
    selected = select_folds(results) if results and replay_seeds else []
    evidence = {
        "criterion": "maximize validation Accuracy; ties keep first trial in ascending trial order",
        "search": search_dir.name,
        "search_summary": summary,
        "hparam_seed": hparam_seed,
        "search_training_seed": None,
        "replay_training_seeds": replay_seeds,
        "folds": [
            {
                "fold": fold,
                "trial_number": trial,
                "hparam_source": trial_label(trial, hparam_seed),
                "validation_accuracy": results[trial]["scorers"]["val"]["Accuracy"][fold],
            }
            for fold, trial in enumerate(selected)
        ],
    }
    selection_path = job_dir / "selection.json"
    if not selection_path.exists():
        write_json(selection_path, evidence)
    else:
        previous = json.loads(selection_path.read_text(encoding="utf-8"))
        if previous != evidence:
            if previous["search"] == search_dir.name or previous["search_summary"]["completed_trials"]:
                raise ValueError(f"Existing replay selection differs: {selection_path}")
            write_json(selection_path, evidence)

    print(
        f"{model_name} {name}: {summary['completed_trials']}/{summary['attempted_trials']} trials usable; "
        f"{summary['unattempted_trials']} unattempted",
        flush=True,
    )
    if not results:
        print(f"No usable trial for {model_name} {name}. See {selection_path}", flush=True)

    for seed in replay_seeds:
        for fold, trial in enumerate(selected):
            def replay(directory):
                single_fold = copy(dataset)
                single_fold.split_indeces = [dataset.split_indeces[fold]]
                objective(single_fold, seed, directory)(SimpleNamespace(number=trial))
                read_trial(directory, trial, hparam_seed, 1)

            run_attempt(job_dir / f"seed-{seed}" / f"fold-{fold:02d}", retry_failed, replay)


def execute(args, config_path, config, manifest_path, jobs, replay_seeds):
    import fcntl

    home = Path.home().resolve()
    data_root = args.data_root.resolve()
    if data_root == home or not data_root.is_relative_to(home):
        raise ValueError("The data root must be a subdirectory of the Linux home directory.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.run_id):
        raise ValueError(
            "Run ID must start with a letter or digit and use only letters, digits, "
            "dots, underscores or hyphens."
        )

    upstream = args.upstream.resolve()
    git = ["git", "-C", str(upstream)]
    revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    if revision != config["upstream_commit"]:
        raise ValueError(f"Expected pinned TabZilla checkout at {upstream}.")
    if subprocess.check_output([*git, "status", "--porcelain"], text=True).strip():
        raise ValueError(f"Upstream checkout is dirty: {upstream}")
    report = REPO / "docs/data/split-hashes.md"
    manifest_hash = sha256(manifest_path)
    hashes = load_split_hashes(report, manifest_hash)
    datasets = data_root / "datasets"
    if not all((datasets / name / "metadata.json").is_file() for name, _, _ in jobs):
        raise ValueError(f"Prepare every requested dataset first with scripts/data/fetch_tasks.py: {datasets}")

    sys.path.insert(0, str(upstream / "TabZilla"))
    import numpy as np
    import optuna
    import torch
    from tabzilla_alg_handler import get_model
    from tabzilla_datasets import TabularDataset
    from tabzilla_experiment import TabZillaObjective, iteration_callback

    if any(parameters["use_gpu"] for _, _, parameters in jobs) and not torch.cuda.is_available():
        raise ValueError("The selected jobs require the GPU in the project environment.")
    runtime = SimpleNamespace(
        np=np, optuna=optuna, torch=torch, get_model=get_model,
        objective=TabZillaObjective, callback=iteration_callback,
    )
    output = (data_root / "runs" / args.run_id).resolve()
    if not output.is_relative_to(data_root):
        raise ValueError("Run output escapes the Linux data root.")
    output.mkdir(parents=True, exist_ok=True)
    provenance = {
        "manifest_sha256": manifest_hash,
        "split_report_sha256": sha256(report),
        "configuration_sha256": sha256(config_path),
        "runner_sha256": sha256(Path(__file__)),
        "upstream_commit": config["upstream_commit"],
        "search_training_seed": None,
        "replay_training_seeds": replay_seeds,
        "jobs": [list(job[:2]) for job in jobs],
        "python": sys.version,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        "packages": {
            package: version(package) for package in
            ("numpy", "scikit-learn", "torch", "rtdl", "xgboost", "catboost", "lightgbm", "tabpfn")
        },
    }
    with (output / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        record = output / "run.json"
        if record.exists():
            if json.loads(record.read_text(encoding="utf-8")) != provenance:
                raise ValueError("This run ID already belongs to different inputs or settings.")
        else:
            write_json(record, provenance)
        for name, model, parameters in jobs:
            dataset = TabularDataset.read(datasets / name)
            verify_dataset(dataset, name, hashes)
            run_job(runtime, name, model, parameters, dataset, replay_seeds, output, args.retry_failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", help="Execute and keep logs under this run ID; omit for a plan only")
    parser.add_argument("--track", choices=["primary", "tabpfn"], default="primary")
    parser.add_argument("--task-id", type=int, help="Limit to one manifest-selected task")
    parser.add_argument("--model", help="Limit to one model in the selected track")
    parser.add_argument("--upstream", type=Path, default=Path.home() / "src/tabzilla")
    parser.add_argument("--data-root", type=Path, default=Path.home() / "data/tabzilla-repro")
    parser.add_argument(
        "--retry-failed", action="store_true",
        help="Keep previous attempts and retry incomplete steps or searches with no usable trial",
    )
    args = parser.parse_args()
    try:
        config_path = REPO / "configs/experiments.yml"
        manifest_path = REPO / "docs/data/task-manifest.json"
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        jobs = load_jobs(config, manifest, args.track, args.task_id, args.model)
        replay_seeds = config["replay_training_seeds"] if args.track == "primary" else []
        if not jobs or config["search"]["n_opt_trials"] != 0:
            raise ValueError("Expected a nonempty job list with random search only.")

        search_fits = FOLDS * sum(parameters["n_random_trials"] for _, _, parameters in jobs)
        replay_fits = FOLDS * len(jobs) * len(replay_seeds)
        print(f"{args.track}: {len(jobs)} jobs, up to {search_fits} search fits and {replay_fits} replay fits", flush=True)
        for name, model, parameters in jobs:
            device = "GPU" if parameters["use_gpu"] else "CPU"
            print(f"{name}  {model}  {device}  epochs/rounds={parameters['epochs']}")
        if args.run_id:
            execute(args, config_path, config, manifest_path, jobs, replay_seeds)
    except (KeyError, OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"run_all: {exc}\n")


if __name__ == "__main__":
    main()
