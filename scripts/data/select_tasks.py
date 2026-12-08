"""Apply docs/dataset-selection.md using trial labels and OpenML metadata."""

import argparse
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal
from http.client import HTTPException
import json
from pathlib import Path
import re
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen


HARD_TASKS = (
    7, 10, 11, 14, 22, 25, 29, 31, 45, 50, 53, 219, 3561, 3711, 3797, 3896,
    3917, 9890, 9910, 9952, 9956, 9957, 9977, 9981, 14964, 14969, 146065,
    146606, 146607, 146818, 167119, 168335, 168337, 168911, 189354, 189356,
)
MODELS = ("XGBoost", "CatBoost", "LightGBM", "rtdl_FTTransformer", "MLP")
TABPFN = "TabPFNModel"
FOLDS = range(10)
EXPECTED_SOURCES = {"default", *(f"random_{trial}_s0" for trial in range(1, 30))}
CSV_FIELDS = ("dataset_name", "dataset_fold_id", "alg_name", "hparam_source")
TASK_SUFFIX = re.compile(r"openml__.+__(\d+)\Z")
FOLD_SUFFIX = re.compile(r"(.+)__fold_(\d+)\Z")
API = "https://api.openml.org/api/v1/json"


def projected_rows(csv_path):
    """Expose only the four fields needed for label-based selection."""
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, strict=True)
        header = next(reader, [])
        for name in CSV_FIELDS:
            if header.count(name) != 1:
                raise ValueError(f"expected exactly one CSV column {name!r}")
        positions = tuple(header.index(name) for name in CSV_FIELDS)
        assert tuple(header[i] for i in positions) == (
            "dataset_name", "dataset_fold_id", "alg_name", "hparam_source"
        )
        for row in reader:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"CSV record ending on line {reader.line_num} has the wrong width")
            # csv.reader tokenizes the record. No metric value is accessed or passed on.
            yield tuple(row[i] for i in positions)


def published_cells(csv_path):
    cells = defaultdict(set)
    task_names = {}
    for dataset, fold_label, model, source in projected_rows(csv_path):
        if model not in (*MODELS, TABPFN):
            continue
        match = TASK_SUFFIX.fullmatch(dataset)
        if not match or (task := int(match[1])) not in HARD_TASKS:
            continue
        if task_names.setdefault(task, dataset) != dataset:
            raise ValueError(f"candidate task {task} has more than one dataset label")
        fold_match = FOLD_SUFFIX.fullmatch(fold_label)
        if not fold_match or fold_match[1] != dataset or int(fold_match[2]) not in FOLDS:
            raise ValueError(f"unexpected fold label {fold_label!r} for candidate task {task}")
        cells[task, model, int(fold_match[2])].add(source)
    return cells


def write_bytes(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        temporary.write_bytes(content)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def cached_json(path, cache_dir, offline, timeout):
    cache_file = cache_dir / (path.replace("/", "-") + ".json")
    if cache_file.exists():
        return json.loads(cache_file.read_bytes())
    if offline:
        raise ValueError(f"offline cache is missing {cache_file}")

    request = Request(f"{API}/{path}", headers={"Accept": "application/json", "User-Agent": "TabZilla-task-selection/1"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=timeout) as response:
                body = response.read()
            payload = json.loads(body)
            if not isinstance(payload, dict) or "error" in payload:
                raise ValueError(f"OpenML returned an error payload for {path}")
            write_bytes(cache_file, body)
            return payload
        except (OSError, HTTPException, json.JSONDecodeError) as error:
            permanent = isinstance(error, HTTPError) and error.code < 500 and error.code != 429
            if permanent or attempt == 2:
                raise ValueError(f"OpenML request failed for {path}: {error}") from error
            time.sleep(2 ** attempt)


def quality_integer(qualities, name):
    values = [Decimal(str(item["value"])) for item in qualities if item["name"] == name]
    if len(values) != 1 or not values[0].is_finite() or values[0] != values[0].to_integral_value():
        raise ValueError(f"expected one integral OpenML value for {name}")
    return int(values[0])


def task_metadata(task_id, read):
    try:
        task = read(f"task/{task_id}")["task"]
        if int(task["task_id"]) != task_id or int(task["task_type_id"]) != 1:
            raise ValueError("API record is not this supervised classification task")
        [source] = [item["data_set"] for item in task["input"] if item["name"] == "source_data"]
        data_id = int(source["data_set_id"])
        dataset = read(f"data/{data_id}")["data_set_description"]
        if int(dataset["id"]) != data_id:
            raise ValueError("dataset metadata ID differs from the task's dataset ID")
        qualities = read(f"data/qualities/{data_id}")["data_qualities"]["quality"]
        instances = quality_integer(qualities, "NumberOfInstances")
        features = quality_integer(qualities, "NumberOfFeatures")
        classes = quality_integer(qualities, "NumberOfClasses")
        if instances <= 0 or features < 2 or classes < 2:
            raise ValueError(f"invalid qualities {instances=}, {features=}, {classes=}")
        return {
            "task_id": task_id, "dataset_id": data_id, "dataset_name": dataset["name"],
            "dataset_version": int(dataset["version"]), "target": source["target_feature"],
            "NumberOfInstances": instances, "NumberOfFeatures": features,
            "NumberOfClasses": classes, "input_features": features - 1,
            "class_group": "binary" if classes == 2 else "multiclass",
        }
    except (KeyError, TypeError, ValueError, ArithmeticError) as error:
        raise ValueError(f"unusable OpenML metadata for task {task_id}: {error}") from error


def alternate_by_class(rows, limit):
    queues = [deque(row["task_id"] for row in rows if row["class_group"] == group)
              for group in ("binary", "multiclass")]
    selected = []
    while len(selected) < limit and any(queues):
        for queue in queues:
            if queue and len(selected) < limit:
                selected.append(queue.popleft())
    return selected


def manifest(metadata, cells):
    records = []
    for task in sorted(metadata, key=lambda item: item["task_id"]):
        task_id = task["task_id"]
        missing = {}
        trial_mismatches = {}
        for model in MODELS:
            absent = [fold for fold in FOLDS if (task_id, model, fold) not in cells]
            if absent:
                missing[model] = absent
            mismatch = [fold for fold in FOLDS if cells.get((task_id, model, fold), set()) != EXPECTED_SOURCES]
            if mismatch:
                trial_mismatches[model] = mismatch
        records.append({
            **task, "rule_1_suite": True, "rule_2_coverage": not missing,
            "rule_3_exact_search": not trial_mismatches,
            "missing_folds": missing, "trial_label_mismatch_folds": trial_mismatches,
            "size_at_5000": task["NumberOfInstances"] <= 5000 and task["input_features"] <= 64,
            "tabpfn_all_folds": all((task_id, TABPFN, fold) in cells for fold in FOLDS),
        })
    comparable = [row for row in records if row["rule_2_coverage"] and row["rule_3_exact_search"]]
    initial = [row for row in comparable if row["size_at_5000"]]
    instance_limit = 5000 if len(initial) >= 8 else 10000
    for row in records:
        row["rule_4_size"] = row["NumberOfInstances"] <= instance_limit and row["input_features"] <= 64
    eligible = [row for row in comparable if row["rule_4_size"]]
    if len(eligible) < 8:
        selected = []
    elif len(eligible) <= 12:
        selected = [row["task_id"] for row in eligible]
    else:
        selected = alternate_by_class(eligible, 12)
    selected_set = set(selected)
    for row in records:
        row["rule_5_selected"] = row["task_id"] in selected_set
        row["rule_6_report_tabpfn_separately"] = row["rule_5_selected"] and row["tabpfn_all_folds"]
    return {
        "study_id": 379, "openml_api": API, "csv_columns_used": list(CSV_FIELDS),
        "comparison_models": list(MODELS), "initial_eligible_count": len(initial),
        "applied_instance_limit": instance_limit, "input_feature_limit": 64,
        "instance_limit_relaxed": instance_limit == 10000,
        "status": "selection_available" if selected else "insufficient_eligible_tasks",
        "eligible_task_ids": [row["task_id"] for row in eligible], "selected_task_ids": selected,
        "separate_tabpfn_task_ids": [row["task_id"] for row in records if row["rule_6_report_tabpfn_separately"]],
        "tasks": records,
    }


def markdown(report):
    def status(value):
        return "yes" if value else "no"

    def ids(values):
        return ", ".join(str(value) for value in values) or "none"

    lines = [
        "# TabZilla Task Manifest", "",
        "Applies [the task selection rule](../dataset-selection.md) to the frozen "
        f"[OpenML study 379]({API}/study/379) and the published CSV's task, model, fold and source labels.", "",
        f"- Eligible at the initial 5,000-instance limit: {report['initial_eligible_count']}.",
        f"- Applied instance limit: {report['applied_instance_limit']:,}. Input feature limit: 64.",
        f"- Deviation from the initial instance limit: {status(report['instance_limit_relaxed'])}.",
        f"- Eligible task IDs: {ids(report['eligible_task_ids'])}.",
        f"- Selected task IDs in selection order: {ids(report['selected_task_ids'])}.",
        f"- Selected tasks with separate raw `TabPFNModel` coverage: {ids(report['separate_tabpfn_task_ids'])}.", "",
    ]
    if report["status"] == "insufficient_eligible_tasks":
        lines.extend(["Fewer than eight tasks passed at the relaxed limit. Selection requires an author decision.", ""])
    lines.extend([
        "| Task | Dataset | Dataset ID/version | Classes | Instances | OpenML features | Input features | R1 Suite | R2 Coverage | R3 Exact search | R4 Size | R5 Selected | R6 Separate TabPFN |",
        "| ---: | --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- |",
    ])
    for row in report["tasks"]:
        task_id, data_id = row["task_id"], row["dataset_id"]
        fields = ("rule_1_suite", "rule_2_coverage", "rule_3_exact_search", "rule_4_size",
                  "rule_5_selected", "rule_6_report_tabpfn_separately")
        name = row["dataset_name"].replace("|", "\\|")
        lines.append(
            f"| [{task_id}]({API}/task/{task_id}) | {name} | [{data_id}]({API}/data/{data_id}) / {row['dataset_version']} | "
            f"{row['NumberOfClasses']} | {row['NumberOfInstances']} | {row['NumberOfFeatures']} | {row['input_features']} | "
            + " | ".join(status(row[field]) for field in fields) + " |"
        )
    lines.extend(["", "Per-model missing or mismatched folds and exact dataset metadata are recorded in the [JSON manifest](task-manifest.json).", ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="published metadataset_clean.csv")
    parser.add_argument("--cache-dir", type=Path, default=Path("data/raw/openml"))
    parser.add_argument("--output-dir", type=Path, default=Path("docs/data"))
    parser.add_argument("--offline", action="store_true", help="require cached OpenML responses")
    parser.add_argument("--timeout", type=int, default=20, help="timeout in seconds per OpenML attempt")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")

    def read(path):
        return cached_json(path, args.cache_dir, args.offline, args.timeout)

    try:
        cells = published_cells(args.csv)
        study = read("study/379")["study"]
        suite_ids = tuple(sorted(int(item) for item in study["tasks"]["task_id"]))
        if int(study["id"]) != 379 or suite_ids != HARD_TASKS:
            raise ValueError("OpenML study 379 differs from the pinned task list")
        with ThreadPoolExecutor(max_workers=4) as pool:
            metadata = list(pool.map(lambda task: task_metadata(task, read), HARD_TASKS))
        report = manifest(metadata, cells)
        write_bytes(args.output_dir / "task-manifest.md", markdown(report).encode("utf-8"))
        write_bytes(args.output_dir / "task-manifest.json",
                    (json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
    except (OSError, KeyError, TypeError, ValueError, csv.Error) as error:
        parser.exit(2, f"task selection failed: {error}\n")
    return 0 if report["selected_task_ids"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
