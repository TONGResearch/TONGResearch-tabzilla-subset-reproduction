"""Recompute arXiv v4 Table 23 (normalized log loss on the 36 hard tasks) from the published CSV.

Follows the upstream aggregation at naszilla/tabzilla@dd2f32c ("Path 2"):
  results_viz/analysis_utils.py get_tuned_alg_perf, results_viz/1-aggregate-results.ipynb cell 16,
  results_viz/2-performance-rankings.ipynb get_rank_table.
For each algorithm and dataset fold, keep the first row with the lowest validation log loss.
Average test log loss over folds per algorithm and dataset. Min-max normalize per dataset over the
algorithms in the reference population. Rank per dataset (method "min"). Aggregate over the 36 tasks.

Several reference populations are tried, because the population behind the paper is not recorded.
Published values are parsed from the arXiv v4 HTML (table id A5.T23), never typed in.
Train time per 1000 instances needs the metafeatures file and is not compared.
Python 3.10 standard library only; offline; deterministic output.
"""

import argparse
import csv
import hashlib
import math
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from statistics import mean, median, stdev

UPSTREAM = "https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99"
HARD = {7, 10, 11, 14, 22, 25, 29, 31, 45, 50, 53, 219, 3561, 3711, 3797, 3896, 3917, 9890, 9910,
        9952, 9956, 9957, 9977, 9981, 14964, 14969, 146065, 146606, 146607, 146818, 167119, 168335,
        168337, 168911, 189354, 189356}
# upstream ALG_DISPLAY_NAMES (results_viz/analysis_utils.py) -> paper display names
DISPLAY = {"rtdl_MLP": "MLP-rtdl", "rtdl_ResNet": "ResNet", "rtdl_FTTransformer": "FTTransformer",
           "TabPFNModel": "TabPFN"}
PAPER_ALIASES = {"TabPFN∗": "TabPFN", "TabPFN*": "TabPFN"}
# The commented-out cell 7 of 1-aggregate-results.ipynb (L178) lists these three, and TabPFN, as dropped.
# TabPFN stays in population B because the cell is commented out; the report shows which population fits.
DROPPED_3 = {"NAM", "DeepFM", "TabTransformer"}
NO_DEFAULT_COPY = {"TabPFN", "LinearModel"}       # notebook cell 14
METRIC = "Log Loss"


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def num(text):
    try:
        v = float(text)
    except ValueError:
        return math.nan
    return v


class TableParser(HTMLParser):
    """Collect the cell texts of each row of the table element with a given id."""

    def __init__(self, table_id):
        super().__init__()
        self.table_id, self.depth, self.rows, self.row, self.cell = table_id, 0, [], None, None

    def handle_starttag(self, tag, attrs):
        if self.depth == 0:
            if dict(attrs).get("id") == self.table_id:
                self.depth = 1
            return
        self.depth += 1
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []

    def handle_endtag(self, tag):
        if self.depth == 0:
            return
        self.depth -= 1
        if tag in ("td", "th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def published_table(html_path):
    parser = TableParser("A5.T23")
    parser.feed(html_path.read_text(encoding="utf-8"))
    out = {}
    for row in parser.rows:
        if len(row) == 11 and row[0] and not row[0][0].isdigit() and row[0] != "Algorithm":
            values = [num(v) for v in row[1:]]
            if all(math.isfinite(v) for v in values[:8]):
                name = PAPER_ALIASES.get(row[0], row[0])
                out[name] = dict(zip(["rank_min", "rank_max", "rank_mean", "rank_median",
                                      "ll_mean", "ll_median", "std_mean", "std_median"], values[:8]))
    if not out:
        raise ValueError("table A5.T23 not found or empty in the HTML file")
    return out


def tuned_cells(csv_path):
    """(display alg, dataset, fold) -> selected test log loss, plus default-copy cells."""
    best = {}  # key -> (val, test)
    best_default = {}
    with csv_path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["target_type"] not in ("binary", "classification"):
                continue
            alg = DISPLAY.get(row["alg_name"], row["alg_name"])
            key = (alg, row["dataset_name"], row["dataset_fold_id"])
            val, test = num(row[f"{METRIC}__val"]), num(row[f"{METRIC}__test"])
            if math.isnan(val):
                continue
            # idxmin keeps the first row among ties, in input order
            if key not in best or val < best[key][0]:
                best[key] = (val, test)
            if row["hparam_source"] == "default" and alg not in NO_DEFAULT_COPY:
                dkey = (alg + " (default)",) + key[1:]
                if dkey not in best_default or val < best_default[dkey][0]:
                    best_default[dkey] = (val, test)
    return ({k: v[1] for k, v in best.items()}, {k: v[1] for k, v in best_default.items()})


def task_id(dataset):
    return int(dataset.rsplit("__", 1)[1])


def aggregate(cells, population):
    """Path 2 for one reference population. Returns per-algorithm summary over the 36 hard tasks."""
    folds = defaultdict(list)
    for (alg, dataset, _fold), test in sorted(cells.items()):
        if alg in population and not math.isnan(test):
            folds[(alg, dataset)].append(test)
    means = {k: mean(v) for k, v in folds.items()}
    by_dataset = defaultdict(dict)
    for (alg, dataset), m in means.items():
        by_dataset[dataset][alg] = m
    per_alg = defaultdict(lambda: {"rank": [], "norm": [], "std": []})
    for dataset, algs in by_dataset.items():
        if task_id(dataset) not in HARD:
            continue
        lo, hi = min(algs.values()), max(algs.values())
        for alg, m in algs.items():
            rank = 1 + sum(1 for other in algs.values() if other < m)  # rank(method="min"), lower is better
            per_alg[alg]["rank"].append(rank)
            if hi > lo:
                per_alg[alg]["norm"].append((m - lo) / (hi - lo))
                scaled = [(x - lo) / (hi - lo) for x in folds[(alg, dataset)]]
                if len(scaled) > 1:
                    per_alg[alg]["std"].append(stdev(scaled))
    summary = {}
    for alg, d in per_alg.items():
        summary[alg] = {
            "n": len(d["rank"]),
            "rank_min": min(d["rank"]), "rank_max": max(d["rank"]),
            "rank_mean": mean(d["rank"]), "rank_median": median(d["rank"]),
            "ll_mean": mean(d["norm"]) if d["norm"] else math.nan,
            "ll_median": median(d["norm"]) if d["norm"] else math.nan,
            "std_mean": mean(d["std"]) if d["std"] else math.nan,
            "std_median": median(d["std"]) if d["std"] else math.nan,
        }
    return summary


FIELDS = ["rank_min", "rank_max", "rank_mean", "rank_median", "ll_mean", "ll_median", "std_mean", "std_median"]


def compare(summary, published):
    """Per field: number of algorithms whose recomputed value rounds to the published value."""
    matches, worst = {}, {}
    for field in FIELDS:
        ok, diffs = 0, []
        for alg, pub in published.items():
            ours = summary.get(alg, {}).get(field, math.nan)
            if math.isnan(ours):
                continue
            digits = 0 if field in ("rank_min", "rank_max") else (1 if field == "rank_median" else 2)
            diff = abs(ours - pub[field])
            diffs.append(diff)
            ok += diff <= 0.5 * 10 ** -digits + 1e-9
        matches[field], worst[field] = ok, max(diffs) if diffs else math.nan
    return matches, worst


def fmt(v, digits=2):
    return "—" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.{digits}f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv", type=Path, help="metadataset_clean.csv")
    ap.add_argument("html", type=Path, help="saved HTML of https://arxiv.org/html/2305.02997v4")
    ap.add_argument("--output", type=Path, default=Path("docs/audit/table23-recompute.md"))
    args = ap.parse_args()

    published = published_table(args.html)
    cells, default_cells = tuned_cells(args.csv)
    all_algs = sorted({k[0] for k in cells})
    populations = {
        "A: all classification labels": set(all_algs),
        "B: without NAM, DeepFM, TabTransformer": set(all_algs) - DROPPED_3,
    }
    with_defaults = dict(cells)
    with_defaults.update(default_cells)
    default_algs = sorted({k[0] for k in default_cells})
    runs = []
    for name, pop in populations.items():
        runs.append((name + "; no default copies", aggregate(cells, pop)))
        copies = {a for a in default_algs if a.removesuffix(" (default)") in pop}  # only copies of members
        runs.append((name + "; with default copies", aggregate(with_defaults, pop | copies)))

    out = ["# Table 23 Recompute", "",
           f"- Published-results CSV: {args.csv.stat().st_size:,} bytes, SHA256 `{sha256(args.csv)}`.",
           f"- Paper HTML (arXiv v4): {args.html.stat().st_size:,} bytes, SHA256 `{sha256(args.html)}`. "
           f"Table A5.T23 parsed: {len(published)} algorithms.",
           f"- Method: upstream Path 2 on `{METRIC}`. "
           f"[selection]({UPSTREAM}/results_viz/analysis_utils.py#L129-L153) · "
           f"[aggregation]({UPSTREAM}/results_viz/1-aggregate-results.ipynb?plain=1#L448-L495) · "
           f"[rank table]({UPSTREAM}/results_viz/2-performance-rankings.ipynb?plain=1#L39-L49)",
           "- A value matches when it equals the published value after rounding to the published precision. "
           "Train time is not compared.", "",
           "## Match count by reference population", "",
           "Each cell: algorithms matching / algorithms compared (largest absolute difference).", "",
           "| Population | " + " | ".join(FIELDS) + " |", "| --- |" + " ---: |" * len(FIELDS)]
    scored = []
    for name, summary in runs:
        matches, worst = compare(summary, published)
        n = sum(1 for a in published if a in summary)
        out.append(f"| {name} | " + " | ".join(f"{matches[f]}/{n} ({fmt(worst[f])})" for f in FIELDS) + " |")
        scored.append((sum(matches.values()), name, summary))
    best_total, best_name, best = max(scored, key=lambda s: s[0])
    out += ["", f"## Per-algorithm values, best-matching population: {best_name}", "",
            "Published value / recomputed value.", "",
            "| Algorithm | tasks | " + " | ".join(FIELDS) + " |", "| --- | ---: |" + " ---: |" * len(FIELDS)]
    for alg in sorted(published, key=lambda a: published[a]["rank_mean"]):
        ours = best.get(alg)
        cells_txt = [f"{fmt(published[alg][f])} / {fmt(ours[f]) if ours else '—'}" for f in FIELDS]
        out.append(f"| {alg} | {ours['n'] if ours else 0} | " + " | ".join(cells_txt) + " |")
    missing = sorted(set(published) - set(best))
    out += ["", "- Published algorithms absent from the CSV after name mapping: "
            + (", ".join(f"`{m}`" for m in missing) or "none") + ".",
            "- `TabPFN` in the CSV is `TabPFNModel`; the paper's `TabPFN∗` is compared against it only as a label match. "
            "Whether they are the same configuration is item B3 of the protocol audit.", ""]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes("\n".join(out).encode("utf-8"))


if __name__ == "__main__":
    main()
