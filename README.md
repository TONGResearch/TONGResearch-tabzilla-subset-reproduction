# TabZilla Subset Reproduction

An independent reproduction of selected results from *When Do Neural Nets Outperform Boosted Trees on Tabular Data?* (NeurIPS 2023 Datasets and Benchmarks). It runs on one laptop GPU and covers:
- 12 of the 36 benchmark tasks;
- five models: XGBoost, CatBoost, LightGBM, FT-Transformer and MLP;
- a separate TabPFN track on the 9 of those tasks where the published results include TabPFN.

Every local result is compared with the authors' published per-fold results under a rule that was fixed and committed before any of them were computed. [Paper, arXiv v4](https://arxiv.org/html/2305.02997v4) · [Authors' repository](https://github.com/naszilla/tabzilla), pinned at `dd2f32c`

## Current status

Stages 1–6 are done, and Batch 1 of Stage 7 has run: XGBoost, CatBoost and LightGBM on all 12 tasks. **30 of these 36 cells are within 2% of the published accuracy.** The neural-network and TabPFN batches are next.

| Stage | Result | Record |
| --- | --- | --- |
| 1. Preparation | Scope, sources and acceptance criteria | [01-preparation](docs/stages/01-preparation.md) |
| 2. Protocol audit | Each protocol field checked against the paper and the pinned code; the comparison target fixed | [protocol audit](docs/protocol-audit.md), [02-protocol-audit](docs/stages/02-protocol-audit.md) |
| 3. Environment | WSL 2, Python 3.10.12, the upstream package pins; each model checked on the device it uses (LightGBM on the CPU, the others on the GPU) | [03-environment](docs/stages/03-environment.md) |
| 4. Data | 12 tasks on the official OpenML folds. Each split was checked against the upstream preprocessing and its hash recorded (360 of 360 arrays). | [task manifest](docs/data/task-manifest.md), [split hashes](docs/data/split-hashes.md), [04-data](docs/stages/04-data.md) |
| 5. Smoke test | Two full LightGBM searches give identical selections and fold metrics, and seed replays match exactly. The upstream unit tests pass, apart from two upstream defects, which are recorded. | [05-smoke](docs/stages/05-smoke.md) |
| 6. Pilot | 15 of 15 pilot jobs completed with no out-of-memory failure. By the upper-bound estimate, the 60 primary cells need about 23 h, the three tree models about 2.3 h of it. The run plan follows from rules fixed before measurement. | [06-pilot](docs/stages/06-pilot.md) |
| 7. Batch 1 | 36 cells, all with 10 usable folds and both seed replays. 30 match; 6 are above the threshold and not yet explained. | [07-batch1](docs/stages/07-batch1.md), [comparison table](results/comparison/comparison.md) |

**Comparison method.** The [comparison rule](docs/comparison-rule.md) was committed before any reference value was computed:
- A cell matches if the local 10-fold mean test accuracy is within 2% (relative) of the published one.
- Seed and fold variation are reported separately.
- Every difference above the threshold needs an explanation backed by evidence, or it is reported as unexplained.

The published [reference values](docs/data/reference-values.md) for all 69 cells were then recomputed independently, and the two computations agree.

## First results: Batch 1

Mean test accuracy over the 10 official folds, compared with the published value under the committed rule. Full per-cell values, seed replays and log loss are in the [comparison table](results/comparison/comparison.md).

| Model | Cells | Match | Above threshold | Median absolute relative difference |
| --- | ---: | ---: | ---: | ---: |
| XGBoost | 12 | 10 | 2 | 0.42% |
| CatBoost | 12 | 10 | 2 | 0.54% |
| LightGBM | 12 | 10 | 2 | 0.89% |
| All | 36 | 30 | 6 | 0.51% |

- Several cells agree almost exactly. 3896 × LightGBM gives the published mean, and two cells on task 25 differ by 0.0075 percentage points.
- XGBoost and LightGBM give identical results with training seeds 1 and 2 on every cell. CatBoost depends on the seed, by up to 1.33 percentage points (standard deviation over three seeds).
- Six cells are above the threshold; the largest difference is −6.49% (10 × XGBoost). A trial-by-trial check against the published rows shows that for 50 × LightGBM the whole difference comes from the tie rule: 299 of 300 trial results are identical, and the published choice among tied trials gives exactly the reference. Two other cells are not explained by ties. ([Stage 7](docs/stages/07-batch1.md))
- For XGBoost and CatBoost on 6 of the 12 tasks, the published file holds more than one run of the same search, and the reference selects over all of them. Three of the six cells above the threshold are of this kind. The paper does not mention it.

## Findings so far

- **Table 23 recompute.** From the published results file, the normalized log loss in the paper's Table 23 can be recomputed for 18 of the 19 algorithms, with one mean off by one rounding step. The TabPFN row cannot be recomputed. ([recompute](docs/audit/table23-recompute.md))
- **LightGBM search range.** The upstream random sampler gives LightGBM learning rates of up to 30, against 0.3 for XGBoost and CatBoost. In the published results, the 11 of 29 random LightGBM trials with a rate above 3 rank far below the others on validation accuracy. ([audit](docs/audit/lightgbm-learning-rate.md), [upstream notes](docs/upstream-notes.md) TZ-U8)
- **Upstream timers.** The training times that upstream saves for every trial are CPU time summed over threads, not elapsed time. In the pilot they ranged from 0.64 to 2.28 times the elapsed time, depending on the model and the task, so training times of different models are not measured on the same scale. The time limits use elapsed time and are not affected. ([Stage 6](docs/stages/06-pilot.md), problem 1; [upstream notes](docs/upstream-notes.md) TZ-U9)
- **Upstream test configuration.** The upstream unit tests for the PyTorch models fail on any machine with a GPU, because of a device setting in the test configuration. The formal runs are not affected. ([Stage 5](docs/stages/05-smoke.md), problem 2)
- **Environment.** TabPFN 0.1.x can no longer download its checkpoint on a fresh install, and the tree libraries need a system OpenMP package that the WSL Ubuntu image lacked. An import-order effect had hidden its absence. ([Stage 3](docs/stages/03-environment.md))

Upstream defects and their planned reports are tracked in [upstream notes](docs/upstream-notes.md). Who did what, including AI assistance, is recorded in [AI_USAGE.md](AI_USAGE.md).

## Next milestone

1. Batch 2 (MLP) is running.
2. Run Batch 3 (FT-Transformer) and Batch 4 (TabPFN), as planned in [Stage 6](docs/stages/06-pilot.md#run-plan-for-stage-7).
3. Write the report and the limitations.
