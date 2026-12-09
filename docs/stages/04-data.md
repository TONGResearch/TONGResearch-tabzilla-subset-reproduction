# Stage 4 Data Record

Stage 4 turns the [task manifest](../data/task-manifest.md) into the dataset directories the upstream experiment script reads, using the official OpenML folds and the pinned upstream preprocessing. This record is filled in from the files the author's own runs write. A value that is not in those files is not written here.

## Inputs

| Item | Value | Source |
| --- | --- | --- |
| Task manifest | 12 tasks: 25, 10, 29, 11, 31, 22, 50, 45, 3561, 53, 3797, 3896 | [`task-manifest.json`](../data/task-manifest.json), SHA-256 `567744222481faf9d9e6f3d8eab444510d960b72c50a5e0f079f3594a332d6d8` |
| Preprocessing | The `openml__<name>__<task>` functions of the pinned upstream code at `dd2f32c` | [`tabzilla_preprocessors_openml.py`](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/tabzilla_preprocessors_openml.py) |
| Splits | OpenML repeat 0, folds 0–9. Validation is the next fold's test set, with wraparound; it is removed from the fold's training set. | [upstream L58–81](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/tabzilla_preprocessors_openml.py#L58-L81) |
| Script | [`scripts/data/fetch_tasks.py`](../../scripts/data/fetch_tasks.py) | — |

Command, run by the author on 2026-12-07 (report written at 23:23:17, UTC+08:00) inside WSL from the repository root:

```bash
~/.venvs/tabzilla-repro/bin/python scripts/data/fetch_tasks.py --upstream ~/src/tabzilla
```

Dataset directories and the OpenML cache are written under `~/data/tabzilla-repro/`, outside the repository. The report with every split hash is [`docs/data/split-hashes.md`](../data/split-hashes.md).

## Checks

| Check | What it shows | Result |
| --- | --- | --- |
| Dataset identity | Each task's OpenML dataset ID, name and version match the manifest. | ok, 12 of 12 |
| Split shape | Each task has one repeat, ten folds and one sample. | ok, 12 of 12 |
| Partition | The ten test folds cover every row exactly once, and each fold's train, validation and test sets partition the rows. | ok, 12 of 12 |
| Upstream equality | The indices the pinned preprocessor writes equal the indices rebuilt from the OpenML file, in order. | ok, 360 of 360 arrays |
| Historical split | Task 29 is also among the five datasets bundled with the upstream unit tests (`TabZilla/unittests/test_datasets/openml__credit-approval__29`). Its bundled indices, read from the pinned commit, are compared with the ones the preprocessor writes today. | ok: all 30 arrays match, in order. The other 11 tasks have no bundled copy. |
| Rerun | A second run from the cache gives a byte-identical report. | ok: on 2026-12-08 at 14:45:59 (UTC+08:00), all 12 tasks printed "verified existing files" and the second report has the same SHA-256 |

The script stops with an error, before writing the report, if any of the first five checks fails, so the report's existence means they passed. Report SHA-256: `944e5011e610bde95ee913755b2105c9681003eaf27f8f7120961f99145cc109`.

**Independent check.** Claude downloaded the 12 split files separately on 2026-12-07 at 22:50 (UTC+08:00) and rebuilt the indices with the upstream rule (`np.setdiff1d(train, val, assume_unique=True)`) without the upstream code. All 12 file hashes and all 360 index hashes equal those in the report.

## Deviations from the original runs

None so far for the data. The splits are the official OpenML folds, which the protocol requires.

## Problems met

1. **OpenML split endpoint, 2026-12-07.** During the day, the split URL of every selected task returned HTTP 200 with the body "Unable to process request. Please contact the developers", and openml-python 0.14.1 failed with `arff.BadLayout`. The same defect is reported in [openml/OpenML#1341](https://github.com/openml/OpenML/issues/1341); see [upstream notes](../upstream-notes.md), TZ-U6. At 22:50 (UTC+08:00) the same day, the URL redirected to `www.openml.org` and served valid split files for all 12 tasks. No local split was used.
