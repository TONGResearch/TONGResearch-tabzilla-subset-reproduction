# Stage 5 Smoke Test Record

Stage 5 checks, before any formal run:
- that the experiment runner gives the same result when run twice;
- that its seed replays work;
- that the upstream unit tests pass in the [Stage 3 environment](03-environment.md).

This record is filled in from the files the author's own runs wrote under `~/data/tabzilla-repro/stage5-*` in WSL. Those directories are outside the repository; the values below are copied from them. A value that is not in those files is not written here.

## Commands

The author ran these inside WSL from the repository root:

```bash
bash scripts/run/run_smoke.sh lightgbm
bash scripts/run/run_smoke.sh upstream
```

- [`run_smoke.sh`](../../scripts/run/run_smoke.sh) works on scratch copies. The repository, the upstream clone at `~/src/tabzilla` and the prepared datasets are not modified.
- The `lightgbm` mode:
  - runs the formal configuration twice on the smallest selected task, task 10 (lymph, 148 rows): LightGBM on the CPU, 30 random trials, `hparam_seed` 0, replay seeds 1 and 2;
  - then compares the two runs exactly with [`compare_lightgbm.py`](../../scripts/run/compare_lightgbm.py).
- The `upstream` mode runs the upstream unit tests in a `git clone --shared` copy checked out at `dd2f32c`.

## LightGBM: repeatability

| Run | Output directory | First run | Second run | Result |
| --- | --- | --- | --- | --- |
| Before `libgomp1` was installed | `stage5-lightgbm.vp7wf7aQ`, finished 2026-12-09 10:14 | 11.78 s, peak RSS 826,144 KiB | 10.56 s, peak RSS 833,652 KiB | Both searches attempted 30 trials and completed all 30. The selected trial and all four fold metrics are identical on every fold. Seed 1 and seed 2 replays match exactly on 10 of 10 folds. |
| After `libgomp1` was installed | `stage5-lightgbm.DzcqZU5u`, finished 2026-12-09 10:59 | 10.03 s, peak RSS 834,372 KiB | 10.50 s, peak RSS 833,152 KiB | Same as above. |

- Times are wall-clock times from `/usr/bin/time -v`.
- Claude compared the two `comparison.json` files directly. The per-fold selections, the fold metrics and the seed 1 and seed 2 replay results are identical before and after the install, for both runs.
- The selected trials for folds 0–9 are 20, 26, 10, 3, 0, 0, 1, 8, 9 and 2.

**Seed replays.** For every fold, the seed 1 and seed 2 replays give the same test accuracy as the search run. The training seed reaches LightGBM as its `seed` parameter. The LightGBM search space has no row or feature sampling (`num_leaves`, `lambda_l1`, `lambda_l2` and `learning_rate` only; [upstream L246–L265](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/models/tree_models.py#L246-L265)), so its training does not depend on the seed, and its seed spread is 0 by construction. This is reported as such and is not treated as evidence of stability.

**Table builder check.** Claude ran `scripts/analysis/build_tables.py` on the first smoke run, writing its output outside the repository. It produced the task 10 LightGBM cell end to end:
- *R* = 0.7381, *P* = 0.7448;
- δ = +0.90%, so the cell is a match;
- fold standard deviation 17.7 pp;
- validation-accuracy ties on 8 of 10 folds.

The ties come from the small validation folds (lymph has 148 rows), which makes the tie rule matter for this task. Because this is a smoke run, the cell is not part of the results.

**Learning rates.** 11 of the 30 trials had LightGBM learning rates between 4.2 and 23.7. This led to the upstream finding TZ-U8 ([audit](../audit/lightgbm-learning-rate.md)).

This smoke run uses the formal configuration, but it is not a formal run, and its numbers are not entered in the comparison tables.

## Upstream unit tests

The second run, after `libgomp1` was installed, is in `stage5-upstream.UfChqg4C`; its summary was written on 2026-12-09 at 10:59. A test is accepted only as listed below. The script checks each listed failure against the log text, and any other failure fails the run.

| Test | Exit status | Outcome | Notes |
| --- | --- | --- | --- |
| `test_experiments` (LinearModel, RandomForest) | 0 | passed | — |
| XGBoost | 0 | passed | — |
| CatBoost | 0 | passed | — |
| LightGBM | 0 | passed | — |
| rtdl_FTTransformer | 1 | known upstream failure | All five subtests fail on a device mismatch; see problem 2. |
| MLP | 1 | known upstream failure | Same as rtdl_FTTransformer. |
| TabPFN | 1 | accepted failure | Only the `openml__collins__3567` subtest fails. That dataset has 15 classes; see problem 3. |
| rtdl_FTTransformer, with `use_gpu: True` | 0 | passed | The test configuration was changed in the scratch copy only. |
| MLP, with `use_gpu: True` | 0 | passed | Same as above. |

The formal configuration sets `use_gpu: true` for both neural models ([`configs/experiments.yml`](../../configs/experiments.yml)). The two `use_gpu: True` rows therefore test the code path that the formal runs use.

## Deviations from the original runs

None in this stage. Changing `use_gpu` in the scratch copy affects only the upstream unit tests, not any experiment.

## Problems met

1. **Missing OpenMP runtime.** In the first upstream run (`stage5-upstream.R3eUFSSK`), the three tree models failed with `OSError: libgomp.so.1`. The cause and the fix are recorded in the [Stage 3 record](03-environment.md), problem 2.
2. **The upstream unit-test configuration fails on a machine with a GPU.** The pinned [`unittests/test_config.yml`](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/unittests/test_config.yml#L15-L18) sets `use_gpu: False`, `gpu_ids: [0]` and `data_parallel: True`.
   - [`BaseModelTorch.to_device()`](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/models/basemodel_torch.py#L28-L33) wraps the model in `nn.DataParallel(device_ids=[0])` whenever `data_parallel` is set.
   - `get_device()` returns `cpu` because `use_gpu` is false.
   - With CUDA available, every training call then fails with `RuntimeError: module must have its parameters and buffers on device cuda:0 (device_ids[0]) but found one of them on device: cpu`. Upstream catches the error during cross-validation, and the test then fails at `AssertionError: 'train' not found in dict_keys([])`.
   - The formal runs are not affected. This is upstream candidate TZ-U7 in the [upstream notes](../upstream-notes.md).
3. **TabPFN class limit.** tabpfn 0.1.8 raises `ValueError: ('The number of classes for this classifier is restricted to ', 10)` on collins, which has 15 classes (`unittests/test_experiments.py`, line 23). TabZilla records the exception, and the test then fails on the empty timers.
   - None of the 9 tasks in the separate TabPFN track is affected: each has at most 4 classes ([task manifest](../data/task-manifest.md)).
   - The test's acceptance text first expected `{}` and was corrected to the `dict_keys([])` that Python 3.10.12 prints.
