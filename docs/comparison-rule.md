# Comparison Rule

Status: **adopted by the author on 2026-12-08 (UTC+08:00), with the four proposed choices below.** This rule must be fixed and committed before any published reference value for the selected tasks is computed and before any local result exists. A change after that point is a deviation, recorded with its reason.

The [protocol audit](protocol-audit.md#recommended-comparison-target) fixed what is compared. This file fixes how a difference is measured, when it counts as a match, and how seed and fold variation are reported. It covers acceptance criteria 1 and 4 of the [reproduction plan](reproduction-plan.md#acceptance-criteria).

## Cells

A cell is one selected task × one model. The primary models are XGBoost, CatBoost, LightGBM, FT-Transformer (`rtdl_FTTransformer`) and `MLP`: 12 × 5 = 60 cells. TabPFN is reported in a separate table on its 9 tasks and is not counted in the summary below.

## Quantities

For each cell and each fold *k* = 0…9, the selected setting is the one with the highest validation accuracy on fold *k* (protocol audit, Hyperparameter selection). The fold value is its test accuracy.

| Quantity | Definition |
| --- | --- |
| Reference value *R* | Mean of the 10 fold values computed from the published result file with the upstream rule: rows without a validation value are skipped, and a tie keeps the first row in the file's order. |
| Reproduced value *P* | Mean of the 10 fold values of the local search (search training seed: library defaults, `hparam_seed` 0). This is the run made the same way as the published one. |
| Replay values *P₁*, *P₂* | The same 10 selected settings, retrained with training seeds 1 and 2, then averaged over the folds. |
| Difference | Δ = *P* − *R*, in percentage points (pp). Relative difference δ = Δ / *R*. |
| Fold spread | Standard deviation of the 10 fold values of *P* (ddof = 1). |
| Seed spread | Standard deviation of *P*, *P₁* and *P₂* (ddof = 1). |

The local tie rule is the lowest trial number. The published rule keeps the first row in file order. This difference is listed as a deviation; the report counts how many local folds had a tie.

## When a cell matches

1. **Match:** |δ| ≤ 2%.
2. **Above threshold:** |δ| > 2%. The cell is listed with Δ, δ, both spreads and an explanation. An explanation counts only if it cites evidence: a measured seed spread, a recorded failure, a documented deviation, or a run log. A cell for which no such evidence exists is reported as **unexplained**.
3. **Near-zero guard:** if *R* < 0.05, δ is not computed; the cell is judged on |Δ| ≤ 1 pp instead. Accuracy on the selected tasks is not expected to be near zero, but the guard is fixed in advance as the plan requires.
4. **Incomplete:** if fewer than 10 local folds have a selectable setting (for example, every trial failed on a fold), the cell gets no *P* and is reported as incomplete, with the failure record. If the published file lacks a fold, the cell is reported as not comparable. The selection rule required all 10 published folds, so this should not occur.

## Seed variation and the threshold

The seed spread is reported for every cell. Seeds 1 and 2 retrain the settings chosen with the search seed, without searching again. Their spread therefore measures training noise only, not the noise of the search itself, and the report says so. It is evidence for an explanation; it does not move the 2% threshold.

## Secondary: log loss

Test log loss, with the setting selected per fold on validation log loss, as in the upstream aggregation. It is reported with Δ and δ for every cell, but it has no pass or fail. If *R* < 0.1, only Δ is reported, because a ratio over a small log loss is unstable. Only the search run has a log-loss value per setting: replays are selected on accuracy, so log loss has no seed spread.

## Summary reported

- The number of cells in each class: match, above threshold (explained), above threshold (unexplained), incomplete and not comparable.
- The median and maximum |δ| over the compared cells.
- No pooled significance test. With one published run per cell, there is no published variance to test against.

## Decisions taken

The author chose the proposed option for each item.

| Item | Chosen | Alternative not taken |
| --- | --- | --- |
| Value compared with *R* | *P*: the search run, made the same way as the published one | Mean of *P*, *P₁* and *P₂*. Less noisy, but the published value is a single run. |
| Threshold denominator | *R* | (*P* + *R*) / 2. This is symmetric, but the plan speaks of a difference from the published result. |
| Near-zero guard | *R* < 0.05 → judged on 1 pp | Another cut-off |
| Log-loss guard | *R* < 0.1 → Δ only | Another cut-off |
