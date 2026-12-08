#!/usr/bin/env python3
"""Prepare manifest-selected OpenML tasks with the pinned TabZilla preprocessor."""

import argparse
from dataclasses import dataclass
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np


UPSTREAM_COMMIT = "dd2f32cee8c404b30f61efa55577572c6680ab99"
UPSTREAM_SOURCE = f"https://github.com/naszilla/tabzilla/blob/{UPSTREAM_COMMIT}/TabZilla"
FOLDS = 10
SPLITS = ("train", "val", "test")
DATASET_FILES = ("X.npy.gz", "y.npy.gz", "split_indeces.npy.gz", "metadata.json")
DEFAULT_REPORT = Path("docs/data/split-hashes.md")
FIXTURE_ROOT = Path("TabZilla/unittests/test_datasets")


@dataclass(frozen=True)
class TaskEvidence:
    row: dict
    dataset_name: str
    split_hashes: list
    arff_bytes: int
    arff_sha256: str
    arff_url: str
    historical_fixture: str | None


def load_manifest(path, task_ids):
    raw = path.read_bytes()
    manifest = json.loads(raw)
    selected = manifest["selected_task_ids"]
    if manifest["status"] != "selection_available" or not selected:
        raise ValueError("The manifest has no completed task selection.")
    if len(set(selected)) != len(selected):
        raise ValueError("The manifest repeats a selected task ID.")
    if task_ids and (len(set(task_ids)) != len(task_ids) or set(task_ids) - set(selected)):
        raise ValueError("--task-id values must be distinct IDs selected in the manifest.")
    by_id = {row["task_id"]: row for row in manifest["tasks"]}
    if len(by_id) != len(manifest["tasks"]) or set(selected) - set(by_id):
        raise ValueError("The manifest needs one metadata row for each selected task.")
    return (
        [by_id[task_id] for task_id in selected if not task_ids or task_id in task_ids],
        hashlib.sha256(raw).hexdigest(),
    )


def load_preprocessors(upstream, cache, task_ids):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(upstream), *args], text=True).strip()

    if git("rev-parse", "HEAD") != UPSTREAM_COMMIT:
        raise ValueError(f"Upstream HEAD must be {UPSTREAM_COMMIT}.")
    if git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError(f"The upstream checkout is dirty: {upstream}")

    import openml

    cache.mkdir(parents=True, exist_ok=True)
    openml.config.set_root_cache_directory(str(cache))
    source = upstream / "TabZilla"
    sys.path.insert(0, str(source))
    sys.dont_write_bytecode = True
    registry = source / "openml_easy_import_list.txt"
    selected_lines = [
        line for line in registry.read_text(encoding="utf-8").split()
        if int(line) in task_ids
    ]
    previous_dir = Path.cwd()
    # The upstream module reads this list relative to its working directory.
    # Filter its input list in scratch space to avoid fetching unrelated task metadata.
    with tempfile.TemporaryDirectory(prefix=".registry-", dir=cache.parent) as registry_dir:
        (Path(registry_dir) / registry.name).write_text(
            "\n".join(selected_lines) + "\n", encoding="utf-8"
        )
        try:
            os.chdir(registry_dir)
            from tabzilla_preprocessors_openml import preprocessor_dict
        finally:
            os.chdir(previous_dir)
    return openml, preprocessor_dict


def validate_splits(task, dataset, row_count):
    if task.get_split_dimensions() != (1, FOLDS, 1):
        raise ValueError("Expected one OpenML repeat, ten folds, and one sample.")
    if dataset.num_instances != row_count or dataset.split_source != "openml":
        raise ValueError("Upstream dataset row count or split source disagrees with the manifest.")
    if len(dataset.split_indeces) != FOLDS:
        raise ValueError("The prepared dataset must have ten folds.")

    official = [
        task.get_train_test_split_indices(repeat=0, fold=fold, sample=0)
        for fold in range(FOLDS)
    ]
    all_rows = np.arange(row_count)
    all_test = np.concatenate([test for _, test in official])
    if not np.array_equal(np.sort(all_test), all_rows):
        raise ValueError("OpenML test folds do not partition the dataset rows.")

    records = []
    for fold, (official_train, test) in enumerate(official):
        val = official[(fold + 1) % FOLDS][1]
        train = official_train[~np.isin(official_train, val)]
        expected = {"train": train, "val": val, "test": test}
        actual = dataset.split_indeces[fold]
        if not np.array_equal(np.sort(np.concatenate(list(expected.values()))), all_rows):
            raise ValueError(f"Fold {fold} does not partition the dataset rows.")
        for split in SPLITS:
            indices = np.asarray(actual[split])
            if indices.dtype.kind not in "iu" or not np.array_equal(indices, expected[split]):
                raise ValueError(f"Fold {fold} {split} indices disagree with OpenML and TabZilla.")
            payload = indices.astype("<i8", copy=False).tobytes(order="C")
            records.append((fold, split, len(indices), hashlib.sha256(payload).hexdigest()))
    return records


def verify_historical_splits(upstream, name, splits):
    fixture = FIXTURE_ROOT / name / "split_indeces.npy.gz"
    git = ["git", "-C", str(upstream)]
    fixture_directory = subprocess.check_output(
        [*git, "ls-tree", "-d", "--name-only", UPSTREAM_COMMIT, "--", fixture.parent.as_posix()],
        text=True,
    ).strip()
    if not fixture_directory:
        return None

    # The fixture is an object array. Read only the blob from the pinned commit.
    compressed = subprocess.check_output(
        [*git, "show", f"{UPSTREAM_COMMIT}:{fixture.as_posix()}"]
    )
    bundled = np.load(io.BytesIO(gzip.decompress(compressed)), allow_pickle=True)
    if len(bundled) != FOLDS:
        raise ValueError(f"Pinned fixture has an unexpected number of folds: {fixture}")
    for fold, (historical, current) in enumerate(zip(bundled, splits)):
        for split in SPLITS:
            if not np.array_equal(historical[split], current[split]):
                raise ValueError(f"Pinned fixture differs: {name}, fold {fold}, {split}")
    return fixture.as_posix()


def file_payload_hash(path):
    # The gzip header records creation time. Compare the serialized payload.
    opener = gzip.open if path.suffix == ".gz" else Path.open
    digest = hashlib.sha256()
    with opener(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.digest()


def save_dataset(dataset, destination):
    with tempfile.TemporaryDirectory(prefix=".fetch-", dir=destination.parent) as temp_dir:
        prepared = Path(temp_dir) / destination.name
        dataset.write(prepared)
        if destination.is_symlink():
            raise ValueError(f"Dataset destination is a symlink: {destination}")
        if not destination.exists():
            prepared.rename(destination)
            return "written"
        for name in DATASET_FILES:
            old_file = destination / name
            if old_file.is_symlink() or not old_file.is_file():
                raise ValueError(f"Missing or linked dataset artifact: {old_file}")
            if file_payload_hash(old_file) != file_payload_hash(prepared / name):
                raise ValueError(f"Existing artifact differs from freshly prepared data: {old_file}")
    return "verified existing files"


def prepare_task(openml, preprocessors, row, dataset_root, upstream):
    from arff import ArffException

    task_id = row["task_id"]
    metadata_only = dict(download_data=False, download_qualities=False)
    task = openml.tasks.get_task(task_id, download_splits=False, **metadata_only)
    metadata = openml.datasets.get_dataset(task.dataset_id, **metadata_only)
    if (task.dataset_id, metadata.name, int(metadata.version)) != (
        row["dataset_id"], row["dataset_name"], row["dataset_version"]
    ):
        raise ValueError(f"OpenML dataset ID, name or version disagrees with task {task_id}.")

    name = f"openml__{metadata.name}__{task_id}"
    if Path(name).name != name or name not in preprocessors:
        raise ValueError(f"Task {task_id} has no matching pinned upstream preprocessor.")
    url = task.estimation_procedure["data_splits_url"]
    try:
        task = openml.tasks.get_task(task_id, download_splits=True, **metadata_only)
    except ArffException as exc:
        raise ValueError(f"OpenML did not provide a valid ARFF split at {url}: {exc}") from exc
    arff_path = Path(openml.config.get_cache_directory()) / "tasks" / str(task_id) / "datasplits.arff"
    raw_arff = arff_path.read_bytes()
    dataset = preprocessors[name]()
    records = validate_splits(task, dataset, row["NumberOfInstances"])
    historical_fixture = verify_historical_splits(upstream, name, dataset.split_indeces)
    destination = dataset_root / name
    status = save_dataset(dataset, destination)
    print(f"Task {task_id}: {status} at {destination}", flush=True)
    return TaskEvidence(
        row, name, records, len(raw_arff), hashlib.sha256(raw_arff).hexdigest(),
        url, historical_fixture,
    )


def write_report(path, manifest_hash, tasks, diagnostic):
    lines = [
        "# OpenML split hashes",
        "",
        "Scope: " + ("diagnostic task subset" if diagnostic else "all manifest-selected tasks"),
        "",
        f"Task manifest SHA-256: `{manifest_hash}`",
        "",
        f"TabZilla commit: `{UPSTREAM_COMMIT}`",
        "",
        "OpenML repeat 0 and sample 0 are used for all ten folds. TabZilla uses the next",
        "fold's test indices for validation with wraparound and removes them from the",
        f"current OpenML training indices. [Pinned split implementation]({UPSTREAM_SOURCE}/tabzilla_preprocessors_openml.py#L58-L81)",
        "",
        "Each SHA-256 covers the ordered, zero-based row indices as contiguous signed",
        "64-bit little-endian integers. Dataset directories are relative to the data root.",
        "",
        "| Task ID | Dataset ID | Dataset version | Rows | Dataset directory |",
        "| ---: | ---: | ---: | ---: | --- |",
    ]
    for task in tasks:
        row = task.row
        lines.append(
            f"| {row['task_id']} | {row['dataset_id']} | {row['dataset_version']} | "
            f"{row['NumberOfInstances']} | `datasets/{task.dataset_name}` |"
        )
    lines.extend([
        "",
        "## OpenML split files",
        "",
        "These hashes cover the exact bytes of each cached `datasplits.arff`.",
        "",
        "| Task ID | Bytes | SHA-256 | Source |",
        "| ---: | ---: | --- | --- |",
    ])
    for task in tasks:
        lines.append(
            f"| {task.row['task_id']} | {task.arff_bytes} | `{task.arff_sha256}` | "
            f"[OpenML]({task.arff_url}) |"
        )
    lines.extend([
        "",
        "## Historical split comparison",
        "",
        "| Task ID | Pinned fixture | Ordered index comparison |",
        "| ---: | --- | --- |",
    ])
    for task in tasks:
        fixture = task.historical_fixture
        if fixture is None:
            lines.append(f"| {task.row['task_id']} | — | No bundled fixture |")
            continue
        url = f"https://github.com/naszilla/tabzilla/blob/{UPSTREAM_COMMIT}/{fixture}"
        lines.append(
            f"| {task.row['task_id']} | [Bundled split file]({url}) | "
            f"Matched all {len(task.split_hashes)} arrays in order |"
        )
    lines.extend([
        "",
        "## Prepared split hashes",
        "",
        "| Task ID | Fold | Split | Size | SHA-256 |",
        "| ---: | ---: | --- | ---: | --- |",
    ])
    for task in tasks:
        for fold, split, size, digest in task.split_hashes:
            lines.append(f"| {task.row['task_id']} | {fold} | {split} | {size} | `{digest}` |")
    payload = ("\n".join(lines) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".split-hashes-", delete=False) as file:
        temporary_path = Path(file.name)
        try:
            file.write(payload)
            file.close()
            temporary_path.replace(path)
        finally:
            temporary_path.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("docs/data/task-manifest.json"))
    parser.add_argument("--upstream", type=Path, required=True, help="Pinned TabZilla checkout")
    parser.add_argument("--data-root", type=Path, default=Path.home() / "data/tabzilla-repro")
    parser.add_argument("--report", type=Path, help=f"Markdown output; default: {DEFAULT_REPORT}")
    parser.add_argument("--task-id", type=int, action="append", help="Diagnostic subset; repeatable")
    args = parser.parse_args()

    if sys.platform != "linux":
        parser.error("Run this script in the Linux environment (WSL on the project machine).")
    if args.task_id and (args.report is None or args.report.resolve() == DEFAULT_REPORT.resolve()):
        parser.error("--task-id requires a separate diagnostic --report path.")
    data_root = args.data_root.resolve()
    if data_root == Path.home().resolve() or not data_root.is_relative_to(Path.home().resolve()):
        parser.error("--data-root must be a subdirectory of the Linux home directory.")
    dataset_root = data_root / "datasets"
    cache = data_root / "openml-cache"
    if dataset_root.is_symlink() or cache.is_symlink():
        parser.error("Dataset and OpenML cache directories must be real directories under --data-root.")

    try:
        rows, manifest_hash = load_manifest(args.manifest, args.task_id)
        print("Loading the pinned TabZilla preprocessors for the selected tasks.", flush=True)
        task_ids = {row["task_id"] for row in rows}
        upstream = args.upstream.resolve()
        openml, preprocessors = load_preprocessors(upstream, cache, task_ids)
        dataset_root.mkdir(parents=True, exist_ok=True)
        tasks = []
        for row in rows:
            try:
                tasks.append(prepare_task(openml, preprocessors, row, dataset_root, upstream))
            except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as exc:
                raise RuntimeError(f"Task {row['task_id']}: {exc}") from exc
        report = args.report or DEFAULT_REPORT
        write_report(report, manifest_hash, tasks, diagnostic=bool(args.task_id))
        print(f"Wrote {report} for {len(tasks)} task(s).")
    except (ValueError, OSError, KeyError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"fetch_tasks: {exc}\n")


if __name__ == "__main__":
    main()
