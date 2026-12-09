# Stage 7 Batch 1 Record

Batch 1 runs XGBoost, CatBoost and LightGBM on all 12 selected tasks, as the [Stage 6 run plan](06-pilot.md#run-plan-for-stage-7) sets. It is the first formal comparison with the published results.

## Runs

The author ran the three runs in series on 2026-12-09 (UTC+08:00), from 21:30 to 23:39, with sleep disabled on mains power:

```bash
scripts/run/run_all.sh --run-id batch1-xgboost --model XGBoost && scripts/run/run_all.sh --run-id batch1-catboost --model CatBoost && scripts/run/run_all.sh --run-id batch1-lightgbm --model LightGBM
```

| Run | Cells | Selections written | Seed replays completed | Failed trials |
| --- | ---: | ---: | ---: | ---: |
| `batch1-xgboost` | 12 | 12 | 240 of 240 | 0 |
| `batch1-catboost` | 12 | 12 | 240 of 240 | 0 |
| `batch1-lightgbm` | 12 | 12 | 240 of 240 | 0 |

Every cell has 10 usable folds, so none is incomplete. The search budget, limits and seeds are those of [`configs/experiments.yml`](../../configs/experiments.yml); nothing was changed for this batch.

## Comparison

The tables were built with:

```bash
~/.venvs/tabzilla-repro/bin/python -B scripts/analysis/build_tables.py ~/data/tabzilla-repro/runs/batch1-xgboost ~/data/tabzilla-repro/runs/batch1-catboost ~/data/tabzilla-repro/runs/batch1-lightgbm --output-dir results/comparison
```

Output: [`results/comparison/comparison.md`](../../results/comparison/comparison.md) and [`comparison.json`](../../results/comparison/comparison.json). The other 24 primary cells are listed as "not run".

| Status under the [comparison rule](../comparison-rule.md) | Cells |
| --- | ---: |
| Match (within 2% relative) | 30 |
| Above threshold, explained | 0 |
| Above threshold, unexplained | 6 |

The median absolute relative difference is 0.51% and the maximum is 6.49%. By model, 10 of 12 XGBoost cells match, 10 of 12 CatBoost cells and 10 of 12 LightGBM cells.

Several cells agree almost exactly. For example, 3896 × LightGBM gives the published mean accuracy, and 25 × XGBoost and 25 × LightGBM differ by 0.0075 percentage points.

## Seeds

For every XGBoost and LightGBM cell, the replays with training seeds 1 and 2 give exactly the search result on every fold, so these cells are marked seed-invariant in the table. CatBoost depends on the seed: the sample standard deviation over the three seeds reaches 1.33 percentage points (10 × CatBoost and 50 × CatBoost).

## Cells above the threshold

All six stay "unexplained" until there is evidence. The fold spread is the sample standard deviation of test accuracy over the 10 folds; "tied folds" counts folds where more than one trial shares the best validation accuracy.

| Task | Rows | Model | Relative difference | Fold spread (pp) | Tied folds | Seeds 0 / 1 / 2 |
| ---: | ---: | --- | ---: | ---: | ---: | --- |
| 10 | 148 | XGBoost | −6.49% | 9.44 | 9 | identical |
| 10 | 148 | CatBoost | −4.12% | 9.69 | 9 | 0.776 / 0.790 / 0.803 |
| 50 | 294 | CatBoost | −3.61% | 5.09 | 7 | 0.803 / 0.830 / 0.816 |
| 50 | 294 | LightGBM | +2.53% | 3.13 | 8 | identical |
| 53 | 846 | XGBoost | +2.22% | 4.44 | 1 | identical |
| 3797 | 1,156 | LightGBM | −2.58% | 1.76 | 8 | identical |

The first hypothesis was tie-breaking in trial selection: in five of the six cells most folds have several trials tied on validation accuracy, and the published rule (first CSV row) differs from the local rule (lowest trial number), a deviation recorded in the [comparison rule](../comparison-rule.md).

### Checks against the published trial rows

[`check_above_threshold.py`](../../scripts/analysis/check_above_threshold.py) compares each of the six cells with the published rows trial by trial. Local trial 0 is the default configuration and trial *n* is the published `random_<n>_s0`. Output: [`above-threshold-checks.md`](../../results/comparison/above-threshold-checks.md).

```bash
cd scripts/analysis && ~/.venvs/tabzilla-repro/bin/python -B check_above_threshold.py /mnt/d/metadataset_clean.csv --output-dir ../../results/comparison
```

| Task | Model | Reference | Local | Published runs | Identical trials | Local, with the published choice |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 10 | XGBoost | 0.8443 | 0.7895 | 3 | 121 / 300 | 0.8167 |
| 10 | CatBoost | 0.8095 | 0.7762 | 3 | 85 / 300 | 0.7962 |
| 50 | CatBoost | 0.8331 | 0.8030 | 3 | 46 / 300 | 0.7961 |
| 50 | LightGBM | 0.7964 | 0.8166 | 1 | 299 / 300 | **0.7964** |
| 53 | XGBoost | 0.7447 | 0.7612 | 1 | 51 / 300 | 0.7601 |
| 3797 | LightGBM | 0.9421 | 0.9178 | 1 | 123 / 300 | 0.9084 |

What the checks show:

1. **50 × LightGBM: the difference is the tie rule.** 299 of the 300 local (trial, fold) results equal the published rows on both validation and test accuracy. Taking, on each fold, the trial the published reference selected gives 0.7964, exactly the reference. The trials and their results are the same; only the choice among tied trials differs.
2. **53 × XGBoost and 3797 × LightGBM: not the tie rule.** Only 51 and 123 of 300 trial results are identical, and the published choice does not bring the local mean closer to the reference (0.7601 and 0.9084). The trials themselves give different results. These stay unexplained.
3. **The published file holds several runs for some cells.** For XGBoost and CatBoost on tasks 10, 25, 50, 3561, 3797 and 3896 (12 of the 24 cells of these two models), each hyperparameter source appears two or three times per fold; LightGBM never does. The reference then selects the best validation row over all copies. Where there are three copies, the second and third agree on validation and test accuracy and log loss in 3,243 of 3,300 (source, fold) rows, while the first never agrees with the second, so the file looks like one run plus two near-repeats of a different run. Three of the six cells above the threshold (10 × XGBoost, 10 × CatBoost, 50 × CatBoost) are of this kind. Against one copy alone, each of the three is within 2% (−1.7%, −0.9% and −0.8%), but choosing a copy after seeing the result is not allowed by the rule, so they stay unexplained. The pooling is a property of the published artifact and is recorded here; the paper does not mention it.

Two other observations, not tested further:

- Four of the six cells are on the two smallest tasks (148 and 294 rows), where one test sample moves fold accuracy by several points.
- For 50 × CatBoost, seed 1 alone (0.830) is within 0.5% of the reference (0.833).

### Proposed status change

Under the rule, an explanation counts if it cites evidence such as a documented deviation. 50 × LightGBM meets this: the tie rule is a documented deviation, and the trial-by-trial check shows that it accounts for the whole difference. Pending the author's review, the proposed counts are 30 match, 1 above threshold (explained) and 5 above threshold (unexplained).

## Deviations from the original runs

None. The runs use the pinned upstream commit, the official folds and the protocol fixed in Stage 2.

## Problems met

None during the runs.
