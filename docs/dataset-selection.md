# Task Selection Rule

Fixed on 2026-12-06 (UTC+08:00), before any task was selected. The rule uses only task identifiers, the trial labels in the published result file, and OpenML size metadata. No accuracy, log-loss or rank value enters it: the script that applies it reads four label columns of the result file and no metric column. A script in Stage 4 applies it and writes the selection manifest; the manifest is not edited by hand.

## Rule

1. **Candidates.** The 36 OpenML task IDs of the TabZilla benchmark suite. [Protocol audit, Benchmark suite](protocol-audit.md)
2. **Published coverage.** In the published result file, folds 0–9 all have rows for `XGBoost`, `CatBoost`, `LightGBM`, `rtdl_FTTransformer` and `MLP`. [Coverage report](audit/metadataset-coverage.md)
3. **Full published search.** Each of those 50 task-folds contains exactly the labels `default` and `random_1_s0` to `random_29_s0`. Tasks whose cells keep fewer labels are excluded, because the published file does not show why the other labels are missing.
4. **Size.** In the OpenML data qualities of the task's dataset, `NumberOfInstances` ≤ 5,000, and `NumberOfFeatures` − 1 ≤ 64. OpenML counts the target column as a feature, which is why 1 is subtracted. These limits come from the deployment study this reproduction feeds: they keep each task's model input small enough for a microcontroller and its 30-trial search affordable on one laptop GPU.
5. **Count.**
   - If 8 to 12 tasks pass rules 1–4, all of them are used.
   - If more than 12 pass, binary and multiclass tasks are taken alternately, each group in ascending task ID, starting with binary, until 12 are chosen. When one group runs out, the rest come from the other group.
   - If fewer than 8 pass, the instance limit in rule 4 is raised to 10,000 once. The change is recorded as a deviation.
6. **TabPFN.** TabPFN is not a selection criterion. It is reported on the selected tasks where `TabPFNModel` has rows for all ten folds, separately from the other models, until the protocol audit settles item B3.

## What the rule does not use

- No accuracy, log loss, rank, or "top-3" label from the paper, the published file or local runs.
- No judgement about which tasks are interesting.

## Changes

A change to this rule after the manifest exists is a deviation. It is recorded in the stage record with its reason and a link to the commit that made it.
