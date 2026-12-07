# Stage 3 Environment Plan

Drafted 2026-12-06 (UTC+08:00). This plan compares the two package sets that upstream revision `dd2f32c` ships and proposes one for the local runs. The author chooses. Nothing here has been installed yet; every "to measure" row is checked in Stage 3 and its result recorded in the Stage 3 record.

## What upstream ships

| Source | What it pins | Can it run the selected models? |
| --- | --- | --- |
| [README install steps][readme-install] | Python 3.10.12, a `venv`, then [`pip_requirements.txt`][reqs]. The README marks the `venv` step "Mac and Linux only". | XGBoost, CatBoost, LightGBM, `MLP` and `rtdl_FTTransformer`: yes on paper (`rtdl==0.0.13` is listed). TabPFN: no. [`models/tabpfn.py`][tabpfn-import] imports `tabpfn`, which the file does not list. |
| [`TabZilla/Dockerfile`][docker] | Conda envs `gbdt` (xgboost 1.5.0, catboost 1.0.3, lightgbm 3.3.1, [L29–L31][docker-gbdt]) and `torch` (`cudatoolkit=11.3`, [L42][docker-torch]). | No. It installs neither `rtdl` nor `tabpfn`, and its last step [clones `kathrinse/TabSurvey`][docker-clone], not TabZilla. Its Git blob (`848cb2e`) is identical to [TabSurvey's Dockerfile at `0cf49df`][tabsurvey-docker], so it is TabSurvey's file. |

The [protocol audit](protocol-audit.md) treats the Dockerfile's environment names, which match the run scripts, as a clue to the original package versions. Because the file cannot run `rtdl_FTTransformer` or TabPFN, it cannot be the whole environment of the published runs. Which versions those runs used remains unknown (audit item B3 and Stage 2 open item 3).

## Package-by-package

| Package | README path (`pip_requirements.txt`) | Dockerfile | Relevant to |
| --- | --- | --- | --- |
| Python | 3.10.12 | conda default at build time, unpinned | all |
| xgboost | [1.7.6][req-xgb] | 1.5.0 | XGBoost |
| catboost | [1.2][req-cat] | 1.0.3 | CatBoost |
| lightgbm | [4.0.0][req-lgb] | 3.3.1 | LightGBM |
| torch | [1.13.1][req-torch] | conda `pytorch`, unpinned, `cudatoolkit=11.3` | MLP, FT-Transformer, TabPFN |
| rtdl | [0.0.13][req-rtdl] | absent | FT-Transformer |
| tabpfn | absent | absent | TabPFN |
| optuna | [3.2.0][req-optuna] | conda-forge, unpinned | search |
| scikit-learn | [1.3.0][req-sk] | unpinned | splits, metrics |
| openml | [0.14.1][req-openml] | absent | data download |

## Options

1. **README path in WSL2 Ubuntu.** Python 3.10.12 and `pip_requirements.txt` unchanged, plus one added line for `tabpfn`. The wrapper calls `TabPFNClassifier(device='cuda', N_ensemble_configurations=32)` and `fit(..., overwrite_warning=True)` ([L11–L17][tabpfn-call]), which is the pre-2.0 API, so the added pin must be a release with those arguments. It is the only install path upstream documents, it runs every selected model, and it follows the README's "Mac and Linux only" note.
2. **README path on native Windows.** Same packages without WSL2. It departs from the documented platform and adds a difference that is not in the original runs.
3. **Dockerfile versions for the GBDTs, README path for the rest.** Matches the one clue to the original GBDT versions. It mixes two sources, and the clue is weak for the reason above.

**Adopted: option 1.** Claude proposed it and the author chose it on 2026-12-06. Every package version except the `tabpfn` pin comes from one upstream file, so the environment can be named in one line. Option 3 would trade that for a clue that does not hold for two of the six models. The choice is recorded as a deviation either way, because the versions of the original runs are unknown.

Installing WSL2 changes Windows system settings, so the author does it. `wsl --install` was not run in Stage 2.

## To measure in Stage 3

| Check | How | Why |
| --- | --- | --- |
| torch 1.13.1 runs on the local GPU | `torch.cuda.get_arch_list()`, then one forward and backward pass on the GPU | The local GPU is an NVIDIA GeForce RTX 4060 Laptop GPU (8 GB, driver 621.01, read with `nvidia-smi`). Whether this torch build supports it is not yet known. |
| XGBoost `gpu_hist` and CatBoost `task_type=GPU` run | one fit each on a selected task | The GPU config sets both. |
| `tabpfn` pin resolves with `torch==1.13.1` | `pip install` in a clean env, then `pip check` | The pin is the one line not taken from upstream. |
| Upstream tests pass | `python -m unittest unittests.test_experiments`, then `python -m unittests.test_alg <model>` per selected model | The README's own acceptance step. |
| Environment is recorded | `pip freeze` and `nvidia-smi` output saved with the Stage 3 record | Each later run cites it. |

Speed or memory limits on the 8 GB card can change which trials finish inside the time limits. That is measured in Stage 3, not assumed.

[readme-install]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/README.md?plain=1#L62-L79
[reqs]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/pip_requirements.txt
[tabpfn-import]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/models/tabpfn.py#L1
[tabpfn-call]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/models/tabpfn.py#L11-L17
[docker]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/Dockerfile
[docker-gbdt]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/Dockerfile#L29-L31
[docker-torch]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/Dockerfile#L42
[docker-clone]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/Dockerfile#L91
[req-xgb]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/pip_requirements.txt#L108
[req-cat]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/pip_requirements.txt#L10
[req-lgb]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/pip_requirements.txt#L45
[req-torch]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/pip_requirements.txt#L98
[req-rtdl]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/pip_requirements.txt#L86
[req-optuna]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/pip_requirements.txt#L56
[req-sk]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/pip_requirements.txt#L87
[req-openml]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/pip_requirements.txt#L55
[tabsurvey-docker]: https://github.com/kathrinse/TabSurvey/blob/0cf49df3ef24ac62b3a3668671b74d7007cf30be/Dockerfile
