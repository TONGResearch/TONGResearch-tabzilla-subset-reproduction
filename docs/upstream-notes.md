# Upstream Notes

Obstacles met while rebuilding results from `naszilla/tabzilla` at `dd2f32c`, the arXiv v4 paper and the published result file. Each entry records when and where it was met, what was tried, and whether it was reported upstream.

Rules for this file:

- IDs carry the project prefix `TZ-`. An ID is never reused or renumbered; a dropped entry keeps its ID and is marked dropped.

- An entry is added only for an obstacle this reproduction actually hit. Nothing is listed to have something to report.
- One entry is one logical problem. Each becomes at most one issue, one comment or one pull request.
- Before anything is posted, the upstream threads are searched for the same problem. Where a thread exists, the evidence goes there as a comment instead of a new issue.
- The author posts every issue, comment and pull request from their own account. The Link and Response columns are filled in afterwards.

## Search of existing upstream threads

On 2026-12-06 (UTC+08:00), all 107 issues and pull requests of `naszilla/tabzilla`, open and closed, were read through the GitHub REST API. Threads that matched the entries' keywords were read in full, comments included. Codex's independent review then found [#100][i100], which the keyword scan had missed.

- The default branch `main` is still at `dd2f32c` (2024-03-22). Nothing below has been fixed upstream.
- The last maintainer reply in any thread is from 2024-09-23, in [#100][i100]. [#96][i96] and [#99][i99] have no maintainer reply. A response to anything posted now is uncertain; an entry is still worth posting where it helps the next person who hits the same obstacle.

## Entries

| ID | Obstacle | Met in | Evidence | Existing upstream threads | Planned action | Link | Response |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TZ-U1 | The README's install path cannot run TabPFN. [`models/tabpfn.py`][tabpfn] imports `tabpfn`, which [`pip_requirements.txt`][reqs] does not list. No file pins a `tabpfn` release. | Stage 3 planning, 2026-12-06 | Source read. Not yet reproduced by a clean install. | [#76][i76] (closed): on 2023-01-06 a maintainer wrote that `tabpfn` was not in the project's `torch` environment, probably because installing it broke other code. [#99][i99] (open) notes TabPFN is missing from `models/__init__.py`. Neither covers the install instructions. | After the Stage 3 clean install shows the error: one new issue on the install path, citing #76. | — | — |
| TZ-U2 | [`TabZilla/Dockerfile`][docker] is TabSurvey's: it [clones `kathrinse/TabSurvey`][docker-clone] and installs neither `rtdl` nor `tabpfn`. A reader can take it for TabZilla's environment. | Stage 2 audit and Stage 3 planning | Its Git blob (`848cb2e`) is identical to [TabSurvey's Dockerfile at `0cf49df`][tabsurvey-docker]. | None found. | One new issue, low priority. | — | — |
| TZ-U3 | The analysis notebooks read `metadataset.csv` and the column `time__train` ([notebook][nb-read]). The [file the tutorial links][tutorial] is `metadataset_clean.csv`, which has `training_time` instead. The notebooks do not run on the published file as is. | Stage 2 artifact inspection | [Coverage report](audit/metadataset-coverage.md) lists the published file's columns. | [#97][i97] (closed): a user could not find `metadataset.csv`; the maintainer replied that `1-aggregate-results.ipynb` does not need it, but the notebook reads it at the linked line. In [#96][i96] a user gives the workaround of renaming `training_time` to `time__train`. Known, not fixed. | At the end of the reproduction: one small pull request that makes the notebooks read the published file, citing #96 and #97. | — | — |
| TZ-U4 | The TabPFN row of Table 23 cannot be recomputed from the published file. With the same aggregation, the normalized log loss of the other 18 algorithms matches the paper after rounding: all 18 medians and 17 of 18 means, with MLP one rounding step off. But `TabPFNModel` covers 12 of the 36 tasks and gives a different mean. The ranks of every other algorithm also come out lower than published. | Stage 2 Table 23 recompute | [Table 23 recompute](audit/table23-recompute.md) | [#96][i96] (open): a user recomputing the 36-task ranking table from the same file found values that differ from the paper. A maintainer replied that the paper would be corrected and that the main-text comparisons use the same datasets for every algorithm. The last comment, from 2024-03-28, asks which datasets were used and notes that the published file has TabPFN results for only 63 datasets. [#100][i100] (open): a member listed the 98 and 57 tasks of the paper's Tables 1 and 2 on 2024-03-29, which answers the dataset part. No thread says which TabPFN results the 36-task table used. | A comment on #96 with the recompute script and report, after both are committed. No new issue. | — | — |
| TZ-U5 | `tabpfn` 0.1.x, which the TabZilla wrapper needs, cannot load its model on a fresh install. It downloads the checkpoint from the `main` branch of `automl/TabPFN`, which lost the file in commit `599b786` (2025-01-07), and saves the HTML response as the model, which then fails with `UnpicklingError: invalid load key, '\x0a'`. | Stage 3 environment check, 2026-12-07 | [Stage 3 record](stages/03-environment.md), problem 1 | Not searched yet. The defect is in `automl/TabPFN` (now `PriorLabs/TabPFN`), not in TabZilla. | Fixed locally by fetching the file from commit `ed29080` with a hash check. Search the TabPFN issues before deciding whether to post. | — | — |
| TZ-U6 | OpenML does not serve task splits. On 2026-12-07, `https://openml.org/api_splits/get/<id>/Task_<id>_splits.arff` returned HTTP 200 with the 56-byte body "Unable to process request. Please contact the developers" for all 12 selected tasks. openml-python 0.14.1 parses that body as the split file and fails with `arff.BadLayout: Invalid layout of the ARFF file, at line 1`. The official folds, which the protocol requires, cannot be downloaded. | Stage 4 data preparation, 2026-12-07 | Request run by Codex and Claude for each task; openml-python call for task 25 in the Stage 3 environment. On 2026-12-07 at 22:50, the same URL redirected (HTTP 301) to `www.openml.org` and served a valid split file for all 12 tasks, and the openml-python call for task 25 succeeded. | [openml/OpenML#1341](https://github.com/openml/OpenML/issues/1341) (open, 2026-12-02): the same response for task 14952, and HTTP 403 for that task's run predictions. [openml/OpenML#1330](https://github.com/openml/OpenML/issues/1330) (open): split generation failures return an empty or non-error response. The defect is in OpenML, not in TabZilla. | Comment on #1341 asking for an error status and for the already generated split files to be served statically. No new issue. | [comment](https://github.com/openml/OpenML/issues/1341#issuecomment-7472653839), 2026-12-07 | Pending |
| TZ-U7 | The upstream unit tests of the PyTorch models fail on any machine where CUDA is available. [`unittests/test_config.yml`][ut-config] sets `use_gpu: False` with `data_parallel: True` and `gpu_ids: [0]`. [`BaseModelTorch.to_device()`][to-device] wraps the model in `nn.DataParallel(device_ids=[0])` whenever `data_parallel` is set, but `get_device()` returns `cpu` because `use_gpu` is false. Every training call then raises `RuntimeError: module must have its parameters and buffers on device cuda:0 (device_ids[0]) but found one of them on device: cpu`, and the tests of `rtdl_FTTransformer` and `MLP` fail on all five datasets. They pass with `use_gpu: True`. Runs with `use_gpu: true`, as in the shipped GPU configs, are not affected. | Stage 5 smoke test, 2026-12-09 | [Stage 5 record](stages/05-smoke.md), problem 2; logs of both runs in the author's `stage5-upstream.*` directories | Codex searched the issues for `data_parallel`, `DataParallel`, `test_config.yml`, the error text and `rtdl_FTTransformer` on 2026-12-09 and found no thread on this. [#84][i84] and [#89][i89] report other FT-Transformer errors. | The author decides. If posted: one issue, or a one-line pull request that makes the `DataParallel` wrap depend on `self.gpus` (which already checks `use_gpu`), with the test logs. | — | — |
| TZ-U8 | LightGBM's random-search sampler draws the learning rate as `3.0 * 10**U(-2, 1)`, which gives 0.03 to 30 ([`get_random_parameters`][lgbm-random]). The XGBoost and CatBoost samplers in the same file use `U(-2, -1)`, which gives 0.03 to 0.3, and LightGBM's own Optuna range is 0.01 to 0.3 ([`define_trial_parameters`][lgbm-optuna]). With `hparam_seed` 0, 11 of the 29 random trials get a rate above 3 (trials 4, 5, 7, 10, 11, 13, 20, 22, 26, 27, 29). The range dates from commit `30764d4` (2022-09-14). That it is a typo for `U(-2, -1)` is an inference from the other two samplers, not a stated intent. | Stage 5 smoke test, 2026-12-09: 11 of 30 LightGBM trials on task 10 had rates from 4.2 to 23.7, and their validation accuracy was far lower. | [LightGBM learning-rate audit](audit/lightgbm-learning-rate.md). In the published results, which contain 47,540 LightGBM random-trial rows over 1,640 classification folds, the 11 trials above 3 have a mean validation accuracy of 0.755 against 0.832 for the 12 trials at or below 0.3, and a mean within-fold percentile rank of 0.31 against 0.66. Since `random_<n>_s0` is sampled from `RandomState(n)`, this indicates that the published runs used this sampler. | Not searched yet. | Check the paper's appendix for the stated LightGBM range, then search the issues. If not reported: one issue with the audit, and possibly a one-character pull request. Locally the sampler is kept as it is, because the published results used it. | — | — |

## Checked and not filed

| Candidate | Finding | Why not filed |
| --- | --- | --- |
| The README lists `--n_random_trials` with "(default: 10)" ([README][readme-trials]), while the paper uses 30. | The experiment config file is required ([parser][parser]), and every shipped config sets 30 ([example][config]). The parser default applies only if a config leaves the key out. | A run that follows the README gets 30. The help text is misleading, but no run is affected. It can go into a later documentation pull request together with other help-text fixes, if any are found. |
| The per-run results are in cloud storage that needs `gcloud` credentials. | The run script writes them to `gs://tabzilla-results` ([L87][gsutil]). In [#97][i97] a user reports a 403 error when listing that bucket. The aggregated file is on a public Drive folder. | Already reported in #97. This reproduction did not need the bucket. |

## Evidence for the protocol audit

These maintainer statements bear on open audit items. They are statements in a thread, not code, and the audit cites them as such.

- [#95][i95], 2023-12-22: aggregated rankings are taken over the same datasets for every algorithm.
- [#96][i96]: main-text tables compare algorithms over the same number of datasets. Some appendix tables do not, with a caveat in Section D.2.1 of the paper version then current.
- [#76][i76], 2023-01-06: TabPFN was not installed in the main `torch` environment.
- [#100][i100], 2024-03-29: the task lists of Tables 1 (98 tasks) and 2 (57 tasks). On 2024-09-23 a maintainer confirmed that the Table 2 list contains two OpenML tasks, 10101 and 145836, built on the same dataset.

[i76]: https://github.com/naszilla/tabzilla/issues/76
[i95]: https://github.com/naszilla/tabzilla/issues/95
[i96]: https://github.com/naszilla/tabzilla/issues/96
[i97]: https://github.com/naszilla/tabzilla/issues/97
[i99]: https://github.com/naszilla/tabzilla/issues/99
[i100]: https://github.com/naszilla/tabzilla/issues/100
[i84]: https://github.com/naszilla/tabzilla/issues/84
[i89]: https://github.com/naszilla/tabzilla/issues/89
[ut-config]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/unittests/test_config.yml#L15-L18
[lgbm-random]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/models/tree_models.py#L255-L265
[lgbm-optuna]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/models/tree_models.py#L246-L254
[to-device]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/models/basemodel_torch.py#L28-L33
[tabsurvey-docker]: https://github.com/kathrinse/TabSurvey/blob/0cf49df3ef24ac62b3a3668671b74d7007cf30be/Dockerfile
[tabpfn]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/models/tabpfn.py#L1
[reqs]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/pip_requirements.txt
[docker]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/Dockerfile
[docker-clone]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/Dockerfile#L91
[nb-read]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/results_viz/1-aggregate-results.ipynb?plain=1#L23
[tutorial]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/tutorials/analyze_metadataset.ipynb?plain=1#L14
[readme-trials]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/README.md?plain=1#L119-L120
[parser]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/tabzilla_utils.py#L353-L357
[config]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/tabzilla_experiment_config.yml#L10
[gsutil]: https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/scripts/run_experiment_on_instance.sh#L87
