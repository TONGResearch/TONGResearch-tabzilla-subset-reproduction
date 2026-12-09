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

To be filled in from `pilot-summary.json` after the author's run.

| Item | Value | Source |
| --- | --- | --- |
| Run | — | `pilots/stage6-pilot-01/` |
| Jobs completed | — | `pilot-summary.json`, `jobs[].complete` |
| Out-of-memory jobs | — | `jobs[].oom_detected` |
| Peak process memory | — | `jobs[].peak_rss_kib` |
| Peak GPU memory sample | — | `jobs[].gpu_peak_sample_mib` |
| Mean time per ten-fold trial, per model | — | `jobs[].mean_trial_seconds` |
| Estimated primary grid, corrected | — | `estimate.full_grid_estimated_seconds` |
| Estimated primary grid, upper bound | — | `estimate.full_grid_upper_bound_seconds` |

## Run plan for Stage 7

To be written from the measurements, following the rules above.

## Deviations from the original runs

None in this stage. The pilot uses 3 trials instead of 30, only to measure cost; no pilot number enters a comparison.

## Problems met

None yet.
