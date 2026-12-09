"""Check the learning rates of LightGBM's random trials against the published results.

The pinned upstream sampler draws LightGBM's learning rate as 3 * 10**U(-2, 1),
which spans 0.03 to 30. The XGBoost and CatBoost samplers use U(-2, -1), which
spans 0.03 to 0.3. Random trial n is sampled with RandomState(n + 999 * hparam_seed),
so the published row "random_<n>_s0" used the same values as local trial n.
This script recomputes each trial's learning rate with the pinned upstream code
and summarizes the published validation accuracy by learning-rate band.

Run inside WSL:
    ~/.venvs/tabzilla-repro/bin/python -B scripts/analysis/lightgbm_learning_rate.py \
        /mnt/d/metadataset_clean.csv --upstream ~/src/tabzilla
"""

import argparse
from pathlib import Path
import sys

SCRIPTS = Path(__file__).resolve().parents[1]
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS / "analysis"))
from reference_values import CSV_SHA256, sha256, write_bytes  # noqa: E402

PINNED = "dd2f32cee8c404b30f61efa55577572c6680ab99"
BANDS = [(0, 0.3, "≤ 0.3"), (0.3, 3, "0.3–3"), (3, float("inf"), "> 3")]


def band(rate):
    return next(label for low, high, label in BANDS if low < rate <= high)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv", type=Path, help="Author's metadataset_clean.csv")
    parser.add_argument("--upstream", type=Path, default=Path.home() / "src/tabzilla")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/audit/lightgbm-learning-rate.md")
    args = parser.parse_args()

    import subprocess
    revision = subprocess.check_output(["git", "-C", str(args.upstream), "rev-parse", "HEAD"], text=True).strip()
    if revision != PINNED:
        parser.exit(1, f"Expected the pinned upstream checkout at {args.upstream}\n")
    csv_hash = sha256(args.csv)
    if csv_hash != CSV_SHA256:
        parser.exit(1, f"Published CSV SHA-256 differs from the audited artifact: {csv_hash}\n")

    sys.path.insert(0, str(args.upstream / "TabZilla"))
    import torch  # noqa: F401  Load torch first, as the experiment runner does.
    from models.tree_models import LightGBM, XGBoost, CatBoost
    import pandas as pd

    rates = {n: float(LightGBM.get_random_parameters(n)["learning_rate"]) for n in range(1, 30)}
    xgb_max = max(float(XGBoost.get_random_parameters(n)["eta"]) for n in range(1, 30))
    cat_max = max(float(CatBoost.get_random_parameters(n)["learning_rate"]) for n in range(1, 30))

    columns = ["target_type", "alg_name", "dataset_fold_id", "hparam_source", "Accuracy__val"]
    df = pd.read_csv(args.csv, usecols=columns)
    df = df[(df.alg_name == "LightGBM") & df.target_type.isin(["binary", "classification"])]
    df = df.dropna(subset=["Accuracy__val"])
    trial = df.hparam_source.str.extract(r"^random_(\d+)_s0$")[0]
    df = df[trial.notna()].assign(trial=trial.dropna().astype(int))
    df = df[df.trial.isin(rates)]
    df["learning_rate"] = df.trial.map(rates)
    df["band"] = df.learning_rate.map(band)
    # Within each dataset fold, the percentile rank of a trial's validation accuracy (1 = best).
    df["rank_pct"] = df.groupby("dataset_fold_id").Accuracy__val.rank(pct=True)

    lines = [
        "# LightGBM learning rates in the random search", "",
        f"Published CSV SHA-256 `{csv_hash}`. Upstream code at `{PINNED}`.", "",
        "The pinned samplers give these ranges for the 29 random trials (`hparam_seed` 0):", "",
        f"- LightGBM `learning_rate`: {min(rates.values()):.4g} to {max(rates.values()):.4g}",
        f"- XGBoost `eta`: maximum {xgb_max:.4g}",
        f"- CatBoost `learning_rate`: maximum {cat_max:.4g}", "",
        f"The published LightGBM results contain {len(df)} random-trial rows over "
        f"{df.dataset_fold_id.nunique()} classification dataset folds.", "",
        "| Learning rate | Trials | Rows | Mean validation accuracy | Mean within-fold percentile rank |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for _, _, label in BANDS:
        part = df[df.band == label]
        lines.append(
            f"| {label} | {part.trial.nunique()} | {len(part)} | "
            f"{part.Accuracy__val.mean():.4f} | {part.rank_pct.mean():.3f} |"
        )
    lines += ["", "| Trial | Learning rate |", "| ---: | ---: |"]
    lines += [f"| {n} | {rate:.4g} |" for n, rate in rates.items()]
    write_bytes(args.output, ("\n".join(lines) + "\n").encode("utf-8"))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
