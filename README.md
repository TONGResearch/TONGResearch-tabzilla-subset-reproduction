# TabZilla Subset Reproduction

An independent reproduction of selected results from *When Do Neural Nets Outperform Boosted Trees on Tabular Data?* (NeurIPS 2023 Datasets and Benchmarks). It runs on one laptop GPU and covers:
- 12 of the 36 benchmark tasks;
- five models: XGBoost, CatBoost, LightGBM, FT-Transformer and MLP;
- a separate TabPFN track on the 9 of those tasks where the published results include TabPFN.

Every local result is compared with the authors' published per-fold results under a rule that was fixed and committed before any of them were computed. [Paper, arXiv v4](https://arxiv.org/html/2305.02997v4) · [Authors' repository](https://github.com/naszilla/tabzilla), pinned at `dd2f32c`

## Current status

Stages 1–6 are done. Stage 7, the formal runs, starts with Batch 1: XGBoost, CatBoost and LightGBM on all 12 tasks. No formal experiment has run yet, so there is no comparison table.

| Stage | Result | Record |
| --- | --- | --- |
| 1. Preparation | Scope, sources and acceptance criteria | [01-preparation](docs/stages/01-preparation.md) |
| 2. Protocol audit | Each protocol field checked against the paper and the pinned code; the comparison target fixed | [protocol audit](docs/protocol-audit.md), [02-protocol-audit](docs/stages/02-protocol-audit.md) |
| 3. Environment | WSL 2, Python 3.10.12, the upstream package pins; each model checked on the device it uses (LightGBM on the CPU, the others on the GPU) | [03-environment](docs/stages/03-environment.md) |
| 4. Data | 12 tasks on the official OpenML folds. Each split was checked against the upstream preprocessing and its hash recorded (360 of 360 arrays). | [task manifest](docs/data/task-manifest.md), [split hashes](docs/data/split-hashes.md), [04-data](docs/stages/04-data.md) |
| 5. Smoke test | Two full LightGBM searches give identical selections and fold metrics, and seed replays match exactly. The upstream unit tests pass, apart from two upstream defects, which are recorded. | [05-smoke](docs/stages/05-smoke.md) |
| 6. Pilot | 15 of 15 pilot jobs completed with no out-of-memory failure. By the upper-bound estimate, the 60 primary cells need about 23 h, the three tree models about 2.3 h of it. The run plan follows from rules fixed before measurement. | [06-pilot](docs/stages/06-pilot.md) |

**Comparison method.** The [comparison rule](docs/comparison-rule.md) was committed before any reference value was computed:
- A cell matches if the local 10-fold mean test accuracy is within 2% (relative) of the published one.
- Seed and fold variation are reported separately.
- Every difference above the threshold needs an explanation backed by evidence, or it is reported as unexplained.

The published [reference values](docs/data/reference-values.md) for all 69 cells were then recomputed independently, and the two computations agree.

## Findings so far

- **Table 23 recompute.** From the published results file, the normalized log loss in the paper's Table 23 can be recomputed for 18 of the 19 algorithms, with one mean off by one rounding step. The TabPFN row cannot be recomputed. ([recompute](docs/audit/table23-recompute.md))
- **LightGBM search range.** The upstream random sampler gives LightGBM learning rates of up to 30, against 0.3 for XGBoost and CatBoost. In the published results, the 11 of 29 random LightGBM trials with a rate above 3 rank far below the others on validation accuracy. ([audit](docs/audit/lightgbm-learning-rate.md), [upstream notes](docs/upstream-notes.md) TZ-U8)
- **Upstream timers.** The training times that upstream saves for every trial are CPU time summed over threads, not elapsed time. In the pilot they ranged from 0.64 to 2.28 times the elapsed time, depending on the model and the task, so training times of different models are not measured on the same scale. The time limits use elapsed time and are not affected. ([Stage 6](docs/stages/06-pilot.md), problem 1; [upstream notes](docs/upstream-notes.md) TZ-U9)
- **Upstream test configuration.** The upstream unit tests for the PyTorch models fail on any machine with a GPU, because of a device setting in the test configuration. The formal runs are not affected. ([Stage 5](docs/stages/05-smoke.md), problem 2)
- **Environment.** TabPFN 0.1.x can no longer download its checkpoint on a fresh install, and the tree libraries need a system OpenMP package that the WSL Ubuntu image lacked. An import-order effect had hidden its absence. ([Stage 3](docs/stages/03-environment.md))

Upstream defects and their planned reports are tracked in [upstream notes](docs/upstream-notes.md). Who did what, including AI assistance, is recorded in [AI_USAGE.md](AI_USAGE.md).

## Next milestone

1. Run the Stage 6 pilot.
2. Run Batch 1 (the three tree models on all 12 tasks) and publish the first comparison table here.
3. Run the neural-network and TabPFN batches.
