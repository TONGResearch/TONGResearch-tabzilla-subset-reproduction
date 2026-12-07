# Stage 2 Protocol Audit Record

Date 2026-12-06, UTC+08:00. Stage 2 checks the protocol fields that Stage 1 left open against arXiv v4 and upstream revision `dd2f32c`. The field-by-field evidence is in the [protocol audit](../protocol-audit.md). This record lists what changed and what the author still has to decide.

## Corrections to Stage 1 assumptions

- **Epochs.** The planning notes assumed 500 epochs for every model. The run scripts used the GPU config, with 100 epochs or boosting rounds, for XGBoost, CatBoost, MLP and FT-Transformer. Only LightGBM ran with the CPU config's 500. TabPFN does not use epochs. The local run needs a separate config for each model.
- **Score orientation.** Normalized scores are (x − min) / (max − min) for every metric. For log loss, 0 is the best score.
- **Normalization order.** The published rank tables average over folds first and then normalize per dataset. Per-fold normalization exists in the code but does not feed those tables.
- **Search budget scope.** The paper gives 10 hours per algorithm and dataset split. The code gives 10 hours to one search per algorithm and dataset, covering all ten folds, and checks the 2-hour limit between folds.
- **Original results.** The artifact named in the upstream tutorial is in a Google Drive folder. It is not in the cloud bucket considered in Stage 1.

## Still open

1. Whether the Drive artifact reproduces the published values, and with which reference population of algorithms.
2. The TabPFN∗ configuration, its subsample seed, the package release and the checkpoint. The paper describes a 3000-point subsample. None of the run entry points checked contains one.
3. The package versions of the original runs. The Dockerfile's conda environment names match the run scripts, which is a clue but not proof.
4. Why 110 cells of the six-label matrix have fewer than 30 hyperparameter labels in the published file: time-out, failure or cleaning.

Resolved on 2026-12-06: a full download from the author's Drive link has the same size (362,914,885 bytes) and SHA256 as the mirror copy the coverage report used.

## Decisions

On 2026-12-06 the author adopted the following. Claude proposed the options and reasons. The author chose with a later deployment study in mind; that study compares tabular model families under microcontroller memory limits.

| Decision | Choice | Reason |
| --- | --- | --- |
| Primary comparison target | Per-task test accuracy, with the setting selected per fold on validation accuracy and averaged over the 10 folds. It is compared with the same quantity computed from the published file in its row order. | It is the paper's main metric. The deployment study evaluates quantized on-device models by accuracy. A per-cell comparison is possible now that the published file is available. |
| Secondary comparisons | Test log loss on the same basis; rank-1 agreement within the reproduced models; normalized log loss using the original per-dataset bounds as context for Table 23. | Log loss defines the suite. Rank agreement is what the deployment study reports when values cannot be matched. |
| Difference reporting | Percentage-point differences, plus relative differences with a near-zero rule fixed before any comparison. | Relative differences alone are unstable near zero. |
| MLP label | `MLP`, not `rtdl_MLP`. The two are never merged. | `MLP` is the label shown as "MLP" in the paper's tables. Its plain fully connected layers are the same family as the small MLP in the deployment study. |
| Cells with fewer than 30 published labels | Left out of the primary comparison. | Equal labels would not prove equal runs, and the reason for the missing labels is unknown. |
| Task selection | The rule in [dataset-selection.md](../dataset-selection.md), fixed before any task was selected. | Mechanical rule; no performance values used. |
| TabPFN | Reported separately on the selected tasks with full `TabPFNModel` coverage, until item 2 is settled. | The paper's TabPFN∗ setting is not established. |
| Environment for Stage 3 | The README install path (Python 3.10, `pip_requirements.txt`) in WSL2 Ubuntu, plus one pinned `tabpfn` line. The comparison is in `docs/environment-plan.md`. Any difference from the original runs is recorded as a deviation. | It is the only install path upstream documents, and it covers every selected model. The upstream Dockerfile comes from TabSurvey and cannot run FT-Transformer or TabPFN. The package versions of the original runs stay unknown (item 3). |

## Division of work

Claude read the paper and the pinned upstream source and drafted the audit and this record. Codex drafted the artifact inspection and independently reviewed every row of the audit; the audit was revised after that review. Claude recounted Codex's coverage figures with a separate implementation. The author checks every row of the audit against its linked paper section and source line before committing it, and makes the decisions above.
