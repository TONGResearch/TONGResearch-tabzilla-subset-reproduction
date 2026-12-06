# Reproduction Plan

The Windows laptop is the experiment target. Its reported configuration is an Intel Core i9-13900H, 32 GB RAM, and an RTX 4060 Laptop GPU with 8 GB VRAM. Confirm the hardware, operating system, and driver before installing the experiment environment. The preparation stage uses no GPU and makes no claim about measured memory or runtime.

The initial scope is 8–12 of the benchmark’s 36 tasks, with XGBoost, CatBoost, LightGBM, FT-Transformer, MLP, and historical TabPFN as model candidates. Select tasks using documented eligibility and coverage criteria before inspecting their performance. Confirm comparable coverage in the original artifacts. An experiment with a newer TabPFN release would be an extension with its own protocol and results.

## Acceptance criteria

1. Compare the reproduced result with a published result for the same tasks, models, folds, and metric where the artifacts permit it. The project target is a relative difference of at most 2% or a documented explanation supported by evidence. Choose the denominator and a rule for near-zero reference values before reporting comparisons.
2. Record task and dataset identifiers, split hashes, preprocessing, model and checkpoint versions, validation selection, trial budget, seeds, and deviations.
3. Provide a locked environment and a fresh-checkout entry point that executes the experiment and builds the main table. Check the rerun with the environment and tolerance stated in the report.
4. Use at least three independent seeds for stochastic conclusions. Report the variation across seeds separately from variation across cross-validation folds.
5. Produce an English report and an original-versus-reproduced table. Explain differences above the project threshold and identify missing or incomparable cells.
6. Preserve actual failures, resource limits, and unexplained deviations with the associated configuration and evidence.

## Stages and evidence

| Stage | Evidence required |
| --- | --- |
| 1. Preparation | Scope, checked sources, open questions, and disclosure of work performed. |
| 2. Protocol audit | The exact comparison target, original result artifact, pinned source references, and resolved or explicitly open protocol fields. |
| 3. Environment | An inventory, a dependency lock, and a clean installation check. |
| 4. Data | A task selection manifest, download and preparation scripts, and checks for splits, hashes, and leakage. |
| 5. Smoke run | One verified task and CPU model, with a command, exit code, raw output, and a rerun. |
| 6. Pilot | Measured time and memory, observed failures, and a revised workload estimate. |
| 7. Reproduction | Incremental run batches with the intended coverage, raw evidence, and recorded failures. |
| 8. Analysis and delivery | A generated comparison table, a report, limitations, and the fresh-checkout verification outcome. |

The full candidate grid would imply 43,200–64,800 fits if all six models use 30 configurations over ten folds and the entire search is independently repeated for three seeds. This calculation illustrates the workload before exceptions. Use the protocol audit and small pilot to decide which quantities repeat and estimate the actual cost. Each run plan must state the target machine, time estimate, RAM and VRAM limits, expected outputs, and the check that will count as success.

For every experiment, link its result to the source code commit, command, environment, configuration, data and split hashes, and all seed roles. Generate tables from run artifacts. Preserve structured metrics in Git when practical. Record the retrieval method and checksum for logs or other evidence stored externally.
