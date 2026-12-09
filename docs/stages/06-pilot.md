# Stage 6 Pilot Record

Stage 6 measures time, memory and failures on a small part of the grid. It turns them into a run plan for Stage 7, as the [reproduction plan](../reproduction-plan.md#stages-and-evidence) requires.

The decision rules below were written on 2026-12-09, before any pilot measurement existed. Pilot numbers may change the batch sizes and the schedule. They do not change the protocol: the search budget, the time limits, the batch size, the epochs and the seeds stay as in [`configs/experiments.yml`](../../configs/experiments.yml).

## Command

The author runs this inside WSL from the repository root:

```bash
~/.venvs/tabzilla-repro/bin/python -B scripts/run/run_pilot.py --run-id stage6-pilot-01
```

[`run_pilot.py`](../../scripts/run/run_pilot.py) runs 3 trials (the default trial and 2 random trials) for each of the 15 jobs, one job at a time. The 15 jobs are three tasks × the five primary models:
- 3896 (ada_agnostic, 4,562 rows, the largest selected task);
- 45 (splice, 3,190 rows);
- 10 (lymph, 148 rows, the smallest).

Seed replays are off. Each job writes to its own directory under `~/data/tabzilla-repro/pilots/stage6-pilot-01/`, outside the formal runs.

For each job it records:
- wall time and per-trial timers;
- the peak resident memory of the process;
- whole-GPU memory, sampled about once per second with `nvidia-smi`;
- the exit code and any out-of-memory text.

`pilot-summary.json` interpolates two estimates for all 60 primary cells: a corrected estimate and an upper bound.

## Run plan rules, fixed before the pilot

1. **Machine.** Formal runs use only this laptop, in WSL, plugged in, with sleep disabled. No other GPU workload runs at the same time.
2. **One job at a time.** Upstream stops a search at its limits: 7,200 s per trial, checked between folds, and 36,000 s per model and dataset. Running jobs in parallel would slow each job and could change which trials finish inside those limits, so jobs run in series.
3. **Batch order.**
   1. Batch 1: XGBoost, CatBoost and LightGBM on all 12 tasks (36 cells).
   2. Batch 2: MLP (12 cells).
   3. Batch 3: rtdl_FTTransformer (12 cells).
   4. Batch 4: the separate TabPFN track (9 cells).
   
   The tree models come first because they are expected to be the cheapest; the pilot confirms or changes this.
4. **Run size.**
   - Each run is one `run_all.sh` call under its own run ID, for one model, or for one model and one task (`--model`, `--task-id`).
   - Runs are sized so that their upper-bound estimate fits one overnight window of about 10 hours.
   - If a run is interrupted, the same command is repeated. Cells already marked complete are skipped. An incomplete cell needs `--retry-failed`, and its search then starts again as a new attempt; the earlier attempt is kept as evidence.
5. **Out of memory.** If the pilot shows an out-of-memory failure, the formal job still runs with the same settings. The failed trials are recorded, and a cell with fewer than 10 usable folds is reported as incomplete, as the [comparison rule](../comparison-rule.md) sets. Lowering the batch size or the epochs would be a protocol change. It is made only as a separate, labelled extension, never inside the formal grid.
6. **Time limits.** If an estimate exceeds the upstream limit of 36,000 s per cell, the limit applies as upstream sets it. The number of trials actually completed is reported for every cell, and nothing is extended.
7. **First comparison.** Once Batch 1 finishes, `scripts/analysis/build_tables.py` builds the first comparison table. The table is committed and shown in the README. Later batches add cells to the same table.

## Measurements

The author ran the pilot on 2026-12-09 from 12:27 to 13:52 (UTC+08:00). The machine slept for about half an hour during one job (problem 2).

| Item | Value | Source |
| --- | --- | --- |
| Run | `stage6-pilot-01` | `pilots/stage6-pilot-01/` |
| Jobs completed | 15 of 15, each with 3 of 3 usable trials and exit code 0 | `pilot-summary.json`, `jobs[].complete` |
| Out-of-memory jobs | 0 | `jobs[].oom_detected` |
| Peak process memory | 2,087 MiB (3896 × MLP). Tree models 532–742 MiB; MLP and FT-Transformer 2,020–2,087 MiB. | `jobs[].peak_rss_kib` |
| Peak GPU memory sample | 7,907 MiB of 8,188 MiB (3896 × CatBoost), whole device. CatBoost reached 7,704–7,907 MiB on all three tasks, including the 148-row task, so its peak does not grow with task size. The other GPU models peaked at 1,059–4,077 MiB. | `jobs[].gpu_peak_sample_mib` |
| Elapsed time per ten-fold trial | See the table below. The upstream timers are not used (problem 1). | Write times of the per-trial result files |
| Estimated primary grid, corrected | Not usable (problem 1) | `estimate.full_grid_estimated_seconds` is `null` |
| Estimated primary grid, upper bound | 84,363 s = 23.4 h for the 60 primary cells, seed replays included | `estimate.full_grid_upper_bound_seconds` |

Elapsed seconds per ten-fold trial: the mean of trials 1 and 2. For 45 × MLP only trial 2 is used, because the machine slept during trial 1.

| Model | 3896 (4,562 rows) | 45 (3,190 rows) | 10 (148 rows) | Upper bound, 12 tasks |
| --- | ---: | ---: | ---: | ---: |
| XGBoost | 8.5 | 10.4 | 5.2 | 0.8 h |
| CatBoost | 12.2 | 18.1 | 9.2 | 1.3 h |
| LightGBM | 5.0 | 3.9 | 0.2 | 0.2 h |
| rtdl_FTTransformer | 366.8 | 298.4 | 43.7 | 13.8 h |
| MLP | 141.2 | 93.7 | 51.4 | 7.3 h |

The largest single-cell upper bound is 3.04 h (3896 × rtdl_FTTransformer). Every cell is far below the upstream limit of 36,000 s, and every trial below 7,200 s, so the limits are not expected to stop any search.

The tree models are, as expected, the cheapest: Batch 1 needs about 2.3 h in total by the upper bound. The batch order of rule 3 stays.

## Run plan for Stage 7

Before each batch the author checks that sleep is disabled on mains power (problem 2) and that no other GPU workload is running.

All commands run inside WSL from the repository root. Each line is one run under its own run ID; the runs of one batch are chained with `&&`, so they still run one at a time.

| Batch | Runs | Upper bound | Window |
| --- | --- | ---: | --- |
| 1 | `batch1-xgboost`, `batch1-catboost`, `batch1-lightgbm`, one per model | 2.3 h | One evening |
| 2 | `batch2-mlp` | 7.3 h | One night |
| 3 | 12 single-task runs `batch3-ftt-<task>`: night A tasks 3896, 45, 22 (7.2 h); night B the other 9 tasks (6.7 h) | 13.8 h | Two nights |
| 4 | `batch4-tabpfn`, the TabPFN track | Not measured; one default fit per fold | One evening |

FT-Transformer is split by task because its 12 tasks together exceed the 10-hour window, and rule 4 allows a run to cover either one model or one model and one task.

Batch 1:

```bash
scripts/run/run_all.sh --run-id batch1-xgboost --model XGBoost && scripts/run/run_all.sh --run-id batch1-catboost --model CatBoost && scripts/run/run_all.sh --run-id batch1-lightgbm --model LightGBM
```

Each run writes to `~/data/tabzilla-repro/runs/<run ID>/`. After Batch 1, the first comparison table is built with:

```bash
~/.venvs/tabzilla-repro/bin/python -B scripts/analysis/build_tables.py ~/data/tabzilla-repro/runs/batch1-xgboost ~/data/tabzilla-repro/runs/batch1-catboost ~/data/tabzilla-repro/runs/batch1-lightgbm --output-dir results/comparison
```

Cells that no run has covered yet are listed as "not run", apart from "incomplete" cells, whose run left fewer than 10 usable folds.

## Deviations from the original runs

None in this stage. The pilot uses 3 trials instead of 30, only to measure cost; no pilot number enters a comparison.

[`build_tables.py`](../../scripts/analysis/build_tables.py) was checked on copies of the 9 tree-model pilot runs, with their replay seeds relabelled so that it would accept them. It reads them, selects trials and writes both tables; it lists the other 51 primary cells as "not run". Those test tables are not kept, because 3-trial searches say nothing about the comparison.

## Problems met

1. **The upstream timers measure CPU time, so the corrected estimate cannot be used.** `run_pilot.py` sums the four per-fold timers that upstream saves (train, train-eval, validation, test) and takes the rest of the job's wall time as fixed overhead. Upstream's [`Timer`](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/utils/timer.py#L11-L16) uses `time.process_time()`: it counts CPU time over all threads and leaves out time spent waiting. For several jobs the timer sum was larger than the job's wall time, so no overhead could be computed and those cells got no corrected estimate. For 45 × LightGBM, for example, the timers of the 3 trials sum to 31.2 s, and the whole job took 14.6 s.

   - **What was measured instead.** Upstream writes one `*_results.json` per trial when the trial ends. The difference between the write times of consecutive files is the elapsed time of trials 1 and 2. Trial 0 is left out, because its file time also includes start-up. The table under Measurements uses these values.
   - **Timer sum ÷ elapsed time**, mean of trials 1 and 2. 45 × MLP is left out because of problem 2. A value above 1 cannot come from an elapsed-time clock. A value below 1 does not prove the opposite, because the per-fold preprocessing is outside the timers.

     | Model | 3896 | 45 | 10 |
     | --- | ---: | ---: | ---: |
     | XGBoost | 0.67 | 1.04 | 1.44 |
     | CatBoost | 0.87 | 1.51 | 1.82 |
     | LightGBM | 0.64 | 1.62 | 2.28 |
     | rtdl_FTTransformer | 0.93 | 0.94 | 0.84 |
     | MLP | 0.81 | — | 0.80 |
   - **Effect on the plan.** None on the rules: rule 4 already sizes runs by the upper-bound estimate, which scales wall time. The corrected estimate is not used. The upstream time limits are not affected, because they use `time.time()`.
   - **Effect on the comparison.** None on accuracy or log loss. Training times are not compared in this reproduction. The upstream side is recorded as [TZ-U9](../upstream-notes.md).
   - `run_pilot.py` was not changed after the run, so the committed script is the one that produced `pilot-summary.json`.

2. **The machine slept during one job.** For 45 × MLP, the result files of trials 0 and 1 were written at 13:13:20 and 13:45:42, but the job's monotonic clock, which does not advance while the machine is suspended, recorded 264 s for the whole job. The machine was therefore suspended for about 30 minutes. The pilot numbers are not affected: wall times come from the monotonic clock, and the elapsed time of trial 1 of that job is left out above.

   For the formal runs this matters. Upstream checks its time limits with `time.time()`, which does advance during sleep, so a long sleep could end a search that would otherwise have finished. Rule 1 already requires sleep to be disabled; the run plan now asks the author to check it before each batch.
