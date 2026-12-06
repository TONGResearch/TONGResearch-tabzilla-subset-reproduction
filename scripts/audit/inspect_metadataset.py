"""Audit the coverage of the published TabZilla CSV without selecting trials."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import math
from pathlib import Path
import re


UPSTREAM = "https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99"
PAPER = "https://arxiv.org/html/2305.02997v4"
MIRROR_REVISION = "7ad4df2b64e51acf46bc398a70804b157eab943e"
MIRROR = f"https://huggingface.co/datasets/penfever/tunetables-results/blob/{MIRROR_REVISION}/tabzilla_metadata/metadataset_clean.csv"
MIRROR_SHA256 = "2311f47ec82d9b49aa0026e907faaf3802f3d5063183709eae5a613a78df5f08"
DRIVE = "https://drive.google.com/drive/folders/1cHisTmruPHDCYVOYnaqvTdybLngMkB8R?usp=sharing"
DRIVE_COMPARED_BYTES = 84_861_419
TASKS = {
    7: "audiology", 10: "lymph", 11: "balance-scale", 14: "mfeat-fourier",
    22: "mfeat-zernike", 25: "colic", 29: "credit-approval", 31: "credit-g",
    45: "splice", 50: "heart-h", 53: "vehicle", 219: "electricity", 3561: "profb",
    3711: "elevators", 3797: "socmob", 3896: "ada_agnostic", 3917: "kc1",
    9890: "poker-hand", 9910: "Bioresponse", 9952: "phoneme",
    9956: "one-hundred-plants-texture", 9957: "qsar-biodeg", 9977: "nomao",
    9981: "cnae-9", 14964: "artificial-characters", 14969: "GesturePhaseSegmentationProcessed",
    146065: "monks-problems-2", 146606: "higgs", 146607: "SpeedDating",
    146818: "Australian", 167119: "jungle_chess_2pcs_raw_endgame_complete",
    168335: "MiniBooNE", 168337: "guillermo", 168911: "jasmine", 189354: "airlines",
    189356: "albert",
}
FIXED_MODELS = ("XGBoost", "CatBoost", "LightGBM", "rtdl_FTTransformer", "TabPFNModel")
MLPS = ("MLP", "rtdl_MLP")
FOLDS = set(range(10))
TASK_KEY = re.compile(r"openml__.+__(\d+)\Z")
FOLD_KEY = re.compile(r"(.+)__fold_(\d+)\Z")
IDENTIFIERS = ("dataset_name", "dataset_fold_id", "alg_name", "hparam_source")
BASELINE_METRICS = ("Accuracy__val", "Accuracy__test", "Log Loss__val", "Log Loss__test")
MAIN_TRIAL_LABELS = {"default", *(f"random_{trial}_s0" for trial in range(1, 30))}


def finite(value):
    try:
        return math.isfinite(float(value))
    except ValueError:
        return False


def inline(value):
    return "`" + value.replace("|", "\\|").replace("`", "'") + "`"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect(path):
    rows_by_model = Counter()
    rows_by_cell = Counter()
    unmapped = Counter()
    unusual_folds = Counter()
    folds = defaultdict(set)
    usable = defaultdict(set)
    trial_sources = defaultdict(set)
    dataset_models = defaultdict(set)
    task_labels = defaultdict(set)
    total_rows = 0

    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, strict=True)
        header = next(reader, [])
        named_columns = [name for name in header if name]
        if len(named_columns) != len(set(named_columns)):
            raise ValueError("CSV contains duplicate named columns")
        columns = {name: index for index, name in enumerate(header)}
        missing = [name for name in IDENTIFIERS + BASELINE_METRICS if name not in columns]
        if missing:
            raise ValueError("required columns missing: " + ", ".join(missing))

        dataset_i, fold_i, model_i, source_i = (columns[name] for name in IDENTIFIERS)
        metric_indices = [columns[name] for name in BASELINE_METRICS]

        for row in reader:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"CSV record ending at line {reader.line_num} has the wrong width")
            total_rows += 1
            dataset, fold_label, model, source = (row[i] for i in (dataset_i, fold_i, model_i, source_i))
            rows_by_model[model] += 1
            dataset_models[dataset].add(model)
            task_match = TASK_KEY.fullmatch(dataset)
            if not task_match:
                unmapped[dataset] += 1
                continue
            task = int(task_match[1])
            if task not in TASKS:
                continue
            task_labels[task].add(dataset)
            if model not in FIXED_MODELS + MLPS:
                continue
            fold_match = FOLD_KEY.fullmatch(fold_label)
            if not fold_match or fold_match[1] != dataset or int(fold_match[2]) not in FOLDS:
                unusual_folds[fold_label] += 1
                continue
            fold = int(fold_match[2])
            pair = (task, model)
            cell = (*pair, fold)
            rows_by_cell[cell] += 1
            folds[pair].add(fold)
            if source:
                trial_sources[cell].add(source)
            if all(finite(row[index]) for index in metric_indices):
                usable[pair].add(fold)
    if total_rows == 0:
        raise ValueError("CSV contains no data records")
    return (header, total_rows, rows_by_model, rows_by_cell, unmapped, unusual_folds,
            folds, usable, trial_sources, dataset_models, task_labels)


def describe_column(name):
    purpose = {
        "": "Unnamed CSV column. Index or provenance not assumed.",
        "dataset_name": "Dataset label. The OpenML label suffix supplies the task ID.",
        "dataset_fold_id": "Dataset label and fold suffix.",
        "alg_name": "Exact observed algorithm label.",
        "target_type": "Classification or regression target type reported by the source.",
        "hparam_source": "Hyperparameter source label. This does not mark the selected trial.",
        "trial_number": "Numeric trial identifier as provided by the CSV.",
        "alg_hparam_id": "Algorithm and hyperparameter identifier as provided by the CSV.",
        "training_time": "Training time column used in the upstream tutorial.",
    }
    if name in purpose:
        return purpose[name]
    if name.startswith("time__"):
        return "Elapsed time for phase " + inline(name.split("__", 1)[1]) + "."
    if name.startswith("eval-time__"):
        return "Evaluation time for the " + inline(name.split("__", 1)[1]) + " split."
    if "__" in name:
        metric, split = name.rsplit("__", 1)
        if split in {"train", "val", "test"}:
            return f"Metric {inline(metric)} for the {inline(split)} split."
    return "Additional CSV column. See the source tutorial for provenance."


def complete_task_lines(folds):
    lines = ["## Tasks with all ten folds present", "",
             "These are coverage lists. A task enters a list when every named model has a row on each fold.", ""]
    for mlp in MLPS:
        for include_tabpfn in (False, True):
            models = (*FIXED_MODELS[:-1], mlp)
            if include_tabpfn:
                models = (*models, "TabPFNModel")
            complete = [task for task in sorted(TASKS) if all(folds.get((task, model)) == FOLDS for model in models)]
            panel = "Six models including `TabPFNModel`" if include_tabpfn else "Five non-TabPFN models"
            ids = ", ".join(map(str, complete)) or "none"
            lines.append(f"- {panel}, MLP label `{mlp}`. **{len(complete)}/{len(TASKS)} tasks**. IDs {ids}.")
    return lines + [""]


def shortfall_lines(rows_by_cell, sources):
    shortfalls = defaultdict(list)
    for model in (*FIXED_MODELS, *MLPS):
        for task in sorted(TASKS):
            for fold in sorted(FOLDS):
                cell = (task, model, fold)
                count = len(sources.get(cell, set()))
                if cell in rows_by_cell and count < len(MAIN_TRIAL_LABELS):
                    shortfalls[model, task, count].append(fold)
    lines = [
        "## Observed cells with fewer than 30 hyperparameter sources", "",
        "Folds with the same count are grouped within each model and task. This table includes both MLP "
        "labels. Folds with no CSV row appear in the missing-fold matrix instead.", "",
        "| Algorithm label | OpenML task | Affected folds | Distinct source labels |",
        "| --- | ---: | --- | ---: |",
    ]
    for (model, task, count), fold_indices in sorted(shortfalls.items()):
        lines.append(f"| {inline(model)} | {task} | {', '.join(map(str, fold_indices))} | {count} |")
    if not shortfalls:
        lines.append("| — | — | No observed cells below 30 | — |")
    return lines + [""]


def report(path, mlp):
    (header, total_rows, rows_by_model, rows_by_cell, unmapped, unusual_folds,
     folds, usable, sources, dataset_models, task_labels) = inspect(path)
    models = (*FIXED_MODELS[:-1], mlp, FIXED_MODELS[-1])
    expected_per_model = len(TASKS) * len(FOLDS)
    expected = expected_per_model * len(models)
    present = sum(len(folds.get((task, model), set())) for task in TASKS for model in models)
    complete = sum(len(usable.get((task, model), set())) for task in TASKS for model in models)
    digest = sha256(path)
    output = [
        "# TabZilla Original Results Coverage", "",
        f"- CSV size: **{path.stat().st_size:,} bytes**.",
        f"- SHA256: `{digest}`.",
        f"- CSV data rows: **{total_rows:,}** across **{len(dataset_models)}** exact dataset labels "
        f"and **{len(rows_by_model)}** exact algorithm labels.",
        f"- Matrix: {len(TASKS)} tasks × {len(models)} algorithm labels × {len(FOLDS)} folds. "
        f"The MLP column uses `{mlp}`. The other MLP label is counted separately below.", "",
        f"- Matrix totals: **{present:,}/{expected:,}** cells have at least one row. "
        f"**{complete:,}/{expected:,}** cells have a row with finite validation and test accuracy and log loss.", "",
        f"[Published file instructions]({UPSTREAM}/TabZilla/tutorials/analyze_metadataset.ipynb?plain=1#L12-L15) · "
        f"[Task manifest]({UPSTREAM}/scripts/HARD_DATASETS_BENCHMARK.sh#L1-L39)", "",
    ]
    output.extend(["## File provenance", ""])
    if digest == MIRROR_SHA256:
        output.extend([
            f"The input SHA256 matches the published LFS SHA256 `{MIRROR_SHA256}` for the pinned public copy. "
            f"Revision `{MIRROR_REVISION}`. [Public copy]({MIRROR}) · [LFS pointer]({MIRROR.replace('/blob/', '/raw/')})", "",
            f"A prior comparison verified the first {DRIVE_COMPARED_BYTES:,} bytes byte for byte against an anonymous download "
            f"from the authors' Drive folder. The direct transfer did not finish, so the SHA256 of the full Drive object remains unknown. "
            f"[Authors' Drive folder]({DRIVE})", "",
        ])
    else:
        output.extend(["The input hash differs from the verified public copy. The recorded Drive-prefix comparison does not apply to this input.", ""])
    output.extend(complete_task_lines(folds))
    output.extend(["## CSV columns", "", "| # | Column | Role |", "| ---: | --- | --- |"])
    for index, name in enumerate(header, 1):
        output.append(f"| {index} | {inline(name) if name else '(empty header)'} | {describe_column(name)} |")

    output.extend([
        "", "## Compatibility with the upstream aggregation notebook", "",
        "The published download is `metadataset_clean.csv`. The aggregation notebook reads `TabZilla/metadataset.csv` "
        "and uses `time__train` to compute training time per 1,000 instances and to aggregate training time. "
        "The release uses `training_time` for this field and supplies evaluation timings as `eval-time__train`, "
        "`eval-time__val` and `eval-time__test`. The accuracy, log loss, AUC and F1 columns use the expected metric/split convention. "
        "An adapter must make the training-time mapping explicit before running the upstream notebook on the public file. "
        "This inspection does not rename the input or run the notebook.", "",
        f"[Notebook file read]({UPSTREAM}/results_viz/1-aggregate-results.ipynb?plain=1#L21-L26) · "
        f"[Notebook time column]({UPSTREAM}/results_viz/1-aggregate-results.ipynb?plain=1#L49-L54) · "
        f"[Tutorial example]({UPSTREAM}/TabZilla/tutorials/analyze_metadataset.ipynb?plain=1#L57-L62)",
    ])

    multi = sum(count > 1 for count in rows_by_cell.values())
    multi_sources = sum(len(labels) > 1 for labels in sources.values())
    trial_counts = Counter(len(labels) for labels in sources.values())
    output.extend([
        "", "## Row grain and hyperparameter evidence", "",
        "A coverage cell is one task, one exact algorithm label, and one fold. "
        "Several CSV rows can contribute to that cell. The split is represented by wide metric columns, "
        "such as `Accuracy__val`, not by an additional row per split.", "",
        f"- Observed cells across the five fixed algorithms and both MLP variants: {len(rows_by_cell):,}.",
        f"- Cells with multiple CSV rows: {multi:,}. Cells with multiple distinct nonempty `hparam_source` labels: {multi_sources:,}.",
        "- `trial_number` column: " + ("present." if "trial_number" in header else "absent."),
        "- Distribution of distinct hyperparameter-source counts per cell with a nonempty source: "
        + (", ".join(f"{n}: {count}" for n, count in sorted(trial_counts.items())) or "none") + ".",
        "- A source label identifies the trial configuration. Recovering a winner requires the target table's "
        "validation metric, eligible candidates, and tie policy. This audit counts the input rows, without selecting or normalizing results.", "",
        "### Algorithm counts", "",
        "| Exact label | CSV rows (all datasets) | Hard tasks with any fold | Hard cells with a row | Hard cells with finite validation and test accuracy and log loss in one row |",
        "| --- | ---: | ---: | ---: | ---: |",
    ])
    for model in (*FIXED_MODELS, *MLPS):
        observed = [folds.get((task, model), set()) for task in TASKS]
        n_rows = sum(map(len, observed))
        n_usable = sum(len(usable.get((task, model), set())) for task in TASKS)
        output.append(f"| {inline(model)} | {rows_by_model[model]:,} | {sum(map(bool, observed))} | "
                      f"{n_rows}/{expected_per_model} | {n_usable}/{expected_per_model} |")

    other = [model for model in sorted(rows_by_model) if model not in FIXED_MODELS + MLPS]
    if other:
        output.extend(["", "Other exact algorithm labels (CSV row counts): " + ", ".join(
            f"{inline(model)} ({rows_by_model[model]:,})" for model in other) + "."])

    output.extend([
        "", "## Missing fold matrix", "",
        "A dash means every fold from 0 to 9 has at least one row with all four required values. "
        "`absent` lists folds without a CSV row. `incomplete` lists folds with a row but no row in that fold "
        "has finite accuracy and log loss on both validation and test.", "",
        "| OpenML task | Upstream dataset name | " + " | ".join(models) + " |",
        "| ---: | --- | " + " | ".join("---" for _ in models) + " |",
    ])
    for task, name in sorted(TASKS.items()):
        cells = []
        for model in models:
            observed = folds.get((task, model), set())
            absent = sorted(FOLDS - observed)
            incomplete = sorted(observed - usable.get((task, model), set()))
            notes = []
            if absent:
                notes.append("absent " + ", ".join(map(str, absent)))
            if incomplete:
                notes.append("incomplete " + ", ".join(map(str, incomplete)))
            cells.append("; ".join(notes) or "—")
        output.append(f"| {task} | {inline(name)} | " + " | ".join(cells) + " |")

    main_counts = Counter(
        len(sources.get((task, model, fold), set()))
        for task in TASKS for model in models for fold in sorted(FOLDS)
    )
    exact_main = sum(
        sources.get((task, model, fold), set()) == MAIN_TRIAL_LABELS
        for task in TASKS for model in models for fold in sorted(FOLDS)
    )
    output.extend([
        "", "## Distinct hyperparameter sources per fold", "",
        "Each cell lists ten counts in fold order `0` through `9`. The value `0` means there is no nonempty source "
        "label for that fold in the release. The counts describe recorded labels. Failed or omitted trials can be absent.", "",
        "- Six-label matrix histogram (distinct source count → fold cells): "
        + ", ".join(f"{n} → {count}" for n, count in sorted(main_counts.items())) + ".",
        f"- Cells containing exactly `default` and `random_1_s0` through `random_29_s0`: **{exact_main:,}/{expected:,}**.", "",
        "| OpenML task | Upstream dataset name | " + " | ".join(models) + " |",
        "| ---: | --- | " + " | ".join("---" for _ in models) + " |",
    ])
    for task, name in sorted(TASKS.items()):
        cells = [
            ", ".join(str(len(sources.get((task, model, fold), set()))) for fold in sorted(FOLDS))
            for model in models
        ]
        output.append(f"| {task} | {inline(name)} | " + " | ".join(cells) + " |")

    output.append("")
    output.extend(shortfall_lines(rows_by_cell, sources))

    output.extend(["", "## Task and fold mapping checks", "",
                   "Match `openml__<dataset>__<task ID>` by its numeric task suffix. "
                   "Check that `dataset_fold_id` repeats the exact dataset label and ends with `__fold_<0–9>`. "
                   "The dataset name column above is from the pinned task manifest.", ""])
    for task, name in sorted(TASKS.items()):
        expected = f"openml__{name}__{task}"
        labels = sorted(task_labels[task])
        if labels != [expected]:
            output.append(f"- {task}: " + (", ".join(map(inline, labels)) or "no CSV label") + ".")
    output.append(f"- CSV rows without a mappable OpenML task suffix: {sum(unmapped.values()):,}.")
    if unmapped:
        output.append("- Unresolved dataset labels: " + ", ".join(
            f"{inline(name or '(empty)')} ({count:,})" for name, count in sorted(unmapped.items())) + ".")
    output.append(f"- Rows for audited hard-task algorithms with inconsistent fold labels: {sum(unusual_folds.values()):,}.")
    if unusual_folds:
        output.append("- Unresolved fold labels: " + ", ".join(
            f"{inline(name or '(empty)')} ({count:,})" for name, count in sorted(unusual_folds.items())) + ".")

    output.extend([
        "", "## Relation to arXiv v4", "",
        f"- [Tables 1 and 2]({PAPER}#S2) show normalized accuracy. They aggregate over 98 datasets "
        "and 57 datasets with at most 1,250 instances, respectively.",
        f"- [Table 4]({PAPER}#S3) defines the 36 hard tasks and gives the paper's top-three labels. "
        f"[Table 23]({PAPER}#A5.T23) reports normalized log loss across this benchmark suite with incomplete model coverage. "
        "It reports TabPFN* and distinguishes MLP-rtdl from MLP.",
        f"- [Tables 19 and 20]({PAPER}#A4) report additional comparisons on the same 36 tasks for quantile scaling and HPO, respectively.",
        "- The CSV coverage matrix does not establish that its rows reproduce any published aggregate. "
        "Exact table membership, trial selection, algorithm variants and normalization need separate evidence.", "",
    ])
    return "\n".join(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="path to the source CSV")
    parser.add_argument("--output", type=Path, default=Path("docs/audit/metadataset-coverage.md"))
    parser.add_argument("--mlp", choices=MLPS, default="rtdl_MLP", help="exact MLP matrix label")
    args = parser.parse_args()
    try:
        if args.csv.resolve() == args.output.resolve():
            raise ValueError("the CSV and output must be different files")
        result = report(args.csv, args.mlp)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(result.encode("utf-8"))
    except (OSError, UnicodeError, ValueError, csv.Error) as error:
        parser.exit(2, f"audit failed: {error}\n")


if __name__ == "__main__":
    main()
