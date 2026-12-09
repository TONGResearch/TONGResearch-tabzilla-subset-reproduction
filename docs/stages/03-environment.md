# Stage 3 Environment Record

Stage 3 builds the environment chosen in the [environment plan](../environment-plan.md) and checks that it can run every selected model on the local GPU. This record is filled in from the files the author's own runs write to `results/raw/env/`. A value that is not in those files is not written here.

## Setup

| Item | Value | Source |
| --- | --- | --- |
| Host | Windows 11, WSL 2 (kernel `6.18.58.1-microsoft-standard-WSL2`), Ubuntu 22.04 | author; kernel from `env-check.json`, `platform` |
| GPU | NVIDIA GeForce RTX 4060 Laptop GPU, 8188 MiB, driver 621.01, compute capability 8.9 | `results/raw/env/env-check.json`, `nvidia_smi` and `torch_gpu` |
| Python | 3.10.12 | `env-check.json`, `python` |
| Packages | [`env/requirements.txt`](../../env/requirements.txt): upstream `pip_requirements.txt` unchanged, plus `tabpfn==0.1.8`. Installed: torch 1.13.1 (CUDA 11.7 build), xgboost 1.7.6, catboost 1.2, lightgbm 4.0.0, rtdl 0.0.13, tabpfn 0.1.8, optuna 3.2.0, openml 0.14.1 | `results/raw/env/pip-freeze.txt`; CUDA build from `env-check.json`, `torch_gpu` |
| Upstream code | `naszilla/tabzilla` at `dd2f32c`, clean clone | `env-check.json`, `upstream_revision` |

Commands, run by the author inside WSL from the repository root:

```bash
sudo apt-get update && sudo apt-get install -y python3.10-venv git libgomp1
bash env/setup_wsl.sh
~/.venvs/tabzilla-repro/bin/python scripts/env/check_env.py --upstream ~/src/tabzilla
```

## Checks

Results of the author's run on 2026-12-07 at 12:20:55 (UTC+08:00), recorded in `results/raw/env/env-check.json` with `all_ok: true`. The checks train on random numbers (`toy_data()` in `scripts/env/check_env.py`); the training accuracies in the file only show that a model ran, not how well it performs.

| Check | What it shows | Result |
| --- | --- | --- |
| `upstream_revision` | The upstream clone is at `dd2f32c` with no local changes. | ok: `dd2f32cee8c404b30f61efa55577572c6680ab99`, clean |
| `torch_gpu` | torch 1.13.1 runs a forward and backward pass on this GPU; the supported architectures are listed. | ok: `1.13.1+cu117`, CUDA 11.7, capability 8.9, finite gradients; built for `sm_37` to `sm_86` (see below) |
| `xgboost_gpu_hist` | XGBoost trains with `gpu_hist`, as the GPU config sets. | ok: xgboost 1.7.6 |
| `catboost_gpu` | CatBoost trains with `task_type=GPU`. | ok: catboost 1.2 |
| `lightgbm_cpu` | LightGBM trains on the CPU, as the CPU config sets. | ok: lightgbm 4.0.0 |
| `rtdl_import` | The FT-Transformer and MLP-rtdl package imports. | ok: rtdl 0.0.13 |
| `tabpfn_api` | The pinned `tabpfn` accepts `N_ensemble_configurations` and `overwrite_warning`, which the upstream wrapper passes. | ok: tabpfn 0.1.8 |
| `tabpfn_gpu_fit` | TabPFN fits on the GPU. The first fit may download the model checkpoint. | ok, after the fix for problem 1 below |
| `pip check` | No broken requirements. | ok: `No broken requirements found.` (`results/raw/env/pip-check.txt`) |

**GPU architecture.** The torch build lists kernels for `sm_37`, `sm_50`, `sm_60`, `sm_70`, `sm_75`, `sm_80` and `sm_86`, and none for `sm_89`, while the GPU reports capability 8.9. The forward and backward pass still ran on it with finite gradients. The list has no `compute_*` (PTX) entry, so the GPU most likely runs the `sm_86` kernels; this is an inference from the list and was not checked further. Any effect on speed is not measured.

The upstream unit tests named in the README use five datasets bundled with the upstream code (`TabZilla/unittests/test_datasets`) and write their results to `TabZilla/unittests/results/`, which the upstream `.gitignore` does not cover. They are run in Stage 5 on a separate copy of the clone, so the clone used for experiments stays clean.

## Deviations from the original runs

1. **Package versions.** The original runs' versions are unknown (protocol audit, item B3). This environment uses the only install path upstream documents.
2. **TabPFN release.** Upstream pins none. `0.1.8` is the last release before the maintainers marked TabPFN finished ([#76](https://github.com/naszilla/tabzilla/issues/76), 2023-02-08). This is an inference from dates, not evidence of the release the authors used.
3. **Hardware.** One laptop GPU instead of the cloud instances the run scripts create. Its architecture (8.9) is newer than any the pinned torch build targets (see Checks). Its effect on which trials finish inside the time limits is measured in the experiment stage, not assumed.

## Problems met

Each problem met while running the commands above is recorded here with the error text, and in [upstream notes](../upstream-notes.md) if it is an upstream defect.

1. **TabPFN checkpoint download, 2026-12-07.** The first `check_env.py` run failed at `tabpfn_gpu_fit` with `_pickle.UnpicklingError: invalid load key, '\x0a'`. The 225,093-byte file tabpfn saved as its checkpoint was an HTML page. tabpfn 0.1.8 downloads the checkpoint from the `main` branch of `automl/TabPFN` and writes the response without checking it; the file left that branch in commit `599b786` (2025-01-07). Fix: `env/setup_wsl.sh` now fetches it from commit `ed29080`, which added it, and checks its git blob hash `5463723…` (103,350,223 bytes, from the GitHub contents API). The other seven checks passed on the first run.
2. **Missing OpenMP runtime, found 2026-12-09.** The Stage 5 upstream unit tests failed for XGBoost, CatBoost and LightGBM with `OSError: libgomp.so.1: cannot open shared object file: No such file or directory`. The WSL Ubuntu 22.04 image did not have the `libgomp1` package. The Stage 3 check above did not catch this: `check_env.py` imported torch before the tree libraries in one process, and `import torch; import lightgbm` succeeds while `import lightgbm` alone fails (checked in the same environment). The experiment runner also imports torch first, so the Stage 5 LightGBM smoke run passed. The torch wheel ships its own copy of the library (`torch/lib/libgomp-a34b3233.so.1`), and this is most likely what made it load; that mechanism is an inference and was not traced further. The upstream tests import the tree models first, which exposed the missing library. Fixes:
   - The author installed `libgomp1` (12.3.0-1ubuntu1~22.04.3). It is now in the prerequisites above and in `env/setup_wsl.sh`.
   - `check_env.py` now runs each library check in its own Python process.

   The rerun on 2026-12-09 at 10:55:07 (UTC+08:00) passed all eight checks (`results/raw/env/env-check-2026-12-09.json`, `all_ok: true`). The first report, `env-check.json`, is kept as it was. The LightGBM smoke results before and after the install are identical (see the [Stage 5 record](05-smoke.md)).
