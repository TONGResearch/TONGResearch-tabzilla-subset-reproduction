# TabZilla Original Results Coverage

- CSV size: **362,914,885 bytes**.
- SHA256: `2311f47ec82d9b49aa0026e907faaf3802f3d5063183709eae5a613a78df5f08`.
- CSV data rows: **985,310** across **176** exact dataset labels and **22** exact algorithm labels.
- Matrix: 36 tasks × 6 algorithm labels × 10 folds. The MLP column uses `rtdl_MLP`. The other MLP label is counted separately below.

- Matrix totals: **1,800/2,160** cells have at least one row. **1,800/2,160** cells have a row with finite validation and test accuracy and log loss.

[Published file instructions](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/tutorials/analyze_metadataset.ipynb?plain=1#L12-L15) · [Task manifest](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/scripts/HARD_DATASETS_BENCHMARK.sh#L1-L39)

## File provenance

The input SHA256 matches the published LFS SHA256 `2311f47ec82d9b49aa0026e907faaf3802f3d5063183709eae5a613a78df5f08` for the pinned public copy. Revision `7ad4df2b64e51acf46bc398a70804b157eab943e`. [Public copy](https://huggingface.co/datasets/penfever/tunetables-results/blob/7ad4df2b64e51acf46bc398a70804b157eab943e/tabzilla_metadata/metadataset_clean.csv) · [LFS pointer](https://huggingface.co/datasets/penfever/tunetables-results/raw/7ad4df2b64e51acf46bc398a70804b157eab943e/tabzilla_metadata/metadataset_clean.csv)

A prior comparison verified the first 84,861,419 bytes byte for byte against an anonymous download from the authors' Drive folder. The direct transfer did not finish, so the SHA256 of the full Drive object remains unknown. [Authors' Drive folder](https://drive.google.com/drive/folders/1cHisTmruPHDCYVOYnaqvTdybLngMkB8R?usp=sharing)

## Tasks with all ten folds present

These are coverage lists. A task enters a list when every named model has a row on each fold.

- Five non-TabPFN models, MLP label `MLP`. **28/36 tasks**. IDs 7, 10, 11, 14, 22, 25, 29, 31, 45, 50, 53, 219, 3561, 3711, 3797, 3896, 3917, 9952, 9957, 14964, 14969, 146065, 146606, 146607, 146818, 167119, 168911, 189354.
- Six models including `TabPFNModel`, MLP label `MLP`. **12/36 tasks**. IDs 10, 11, 25, 29, 31, 50, 53, 3561, 3797, 9957, 146065, 146818.
- Five non-TabPFN models, MLP label `rtdl_MLP`. **28/36 tasks**. IDs 7, 10, 11, 14, 22, 25, 29, 31, 45, 50, 53, 219, 3561, 3711, 3797, 3896, 3917, 9952, 9957, 14964, 14969, 146065, 146606, 146607, 146818, 167119, 168911, 189354.
- Six models including `TabPFNModel`, MLP label `rtdl_MLP`. **12/36 tasks**. IDs 10, 11, 25, 29, 31, 50, 53, 3561, 3797, 9957, 146065, 146818.

## CSV columns

| # | Column | Role |
| ---: | --- | --- |
| 1 | `dataset_fold_id` | Dataset label and fold suffix. |
| 2 | `dataset_name` | Dataset label. The OpenML label suffix supplies the task ID. |
| 3 | `target_type` | Classification or regression target type reported by the source. |
| 4 | `alg_name` | Exact observed algorithm label. |
| 5 | `hparam_source` | Hyperparameter source label. This does not mark the selected trial. |
| 6 | `Log Loss__train` | Metric `Log Loss` for the `train` split. |
| 7 | `Log Loss__val` | Metric `Log Loss` for the `val` split. |
| 8 | `Log Loss__test` | Metric `Log Loss` for the `test` split. |
| 9 | `AUC__train` | Metric `AUC` for the `train` split. |
| 10 | `AUC__val` | Metric `AUC` for the `val` split. |
| 11 | `AUC__test` | Metric `AUC` for the `test` split. |
| 12 | `Accuracy__train` | Metric `Accuracy` for the `train` split. |
| 13 | `Accuracy__val` | Metric `Accuracy` for the `val` split. |
| 14 | `Accuracy__test` | Metric `Accuracy` for the `test` split. |
| 15 | `F1__train` | Metric `F1` for the `train` split. |
| 16 | `F1__val` | Metric `F1` for the `val` split. |
| 17 | `F1__test` | Metric `F1` for the `test` split. |
| 18 | `training_time` | Training time column used in the upstream tutorial. |
| 19 | `eval-time__train` | Evaluation time for the `train` split. |
| 20 | `eval-time__val` | Evaluation time for the `val` split. |
| 21 | `eval-time__test` | Evaluation time for the `test` split. |

## Compatibility with the upstream aggregation notebook

The published download is `metadataset_clean.csv`. The aggregation notebook reads `TabZilla/metadataset.csv` and uses `time__train` to compute training time per 1,000 instances and to aggregate training time. The release uses `training_time` for this field and supplies evaluation timings as `eval-time__train`, `eval-time__val` and `eval-time__test`. The accuracy, log loss, AUC and F1 columns use the expected metric/split convention. An adapter must make the training-time mapping explicit before running the upstream notebook on the public file. This inspection does not rename the input or run the notebook.

[Notebook file read](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/results_viz/1-aggregate-results.ipynb?plain=1#L21-L26) · [Notebook time column](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/results_viz/1-aggregate-results.ipynb?plain=1#L49-L54) · [Tutorial example](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/tutorials/analyze_metadataset.ipynb?plain=1#L57-L62)

## Row grain and hyperparameter evidence

A coverage cell is one task, one exact algorithm label, and one fold. Several CSV rows can contribute to that cell. The split is represented by wide metric columns, such as `Accuracy__val`, not by an additional row per split.

- Observed cells across the five fixed algorithms and both MLP variants: 2,160.
- Cells with multiple CSV rows: 2,160. Cells with multiple distinct nonempty `hparam_source` labels: 2,160.
- `trial_number` column: absent.
- Distribution of distinct hyperparameter-source counts per cell with a nonempty source: 3: 10, 5: 10, 6: 30, 7: 20, 9: 10, 12: 20, 14: 10, 15: 10, 20: 10, 23: 10, 25: 10, 28: 20, 29: 10, 30: 1980.
- A source label identifies the trial configuration. Recovering a winner requires the target table's validation metric, eligible candidates, and tie policy. This audit counts the input rows, without selecting or normalizing results.

### Algorithm counts

| Exact label | CSV rows (all datasets) | Hard tasks with any fold | Hard cells with a row | Hard cells with finite validation and test accuracy and log loss in one row |
| --- | ---: | ---: | ---: | ---: |
| `XGBoost` | 91,240 | 36 | 360/360 | 360/360 |
| `CatBoost` | 85,940 | 35 | 350/360 | 350/360 |
| `LightGBM` | 49,190 | 32 | 320/360 | 320/360 |
| `rtdl_FTTransformer` | 52,290 | 29 | 290/360 | 290/360 |
| `TabPFNModel` | 18,900 | 12 | 120/360 | 120/360 |
| `MLP` | 52,780 | 36 | 360/360 | 360/360 |
| `rtdl_MLP` | 50,350 | 36 | 360/360 | 360/360 |

Other exact algorithm labels (CSV row counts): `DANet` (35,780), `DecisionTree` (52,500), `DeepFM` (25,800), `KNN` (48,030), `LinearModel` (50,220), `NAM` (20,230), `NODE` (20,530), `RandomForest` (51,900), `SAINT` (16,970), `STG` (43,500), `SVM` (37,530), `TabNet` (57,660), `TabTransformer` (33,270), `VIME` (42,510), `rtdl_ResNet` (48,190).

## Missing fold matrix

A dash means every fold from 0 to 9 has at least one row with all four required values. `absent` lists folds without a CSV row. `incomplete` lists folds with a row but no row in that fold has finite accuracy and log loss on both validation and test.

| OpenML task | Upstream dataset name | XGBoost | CatBoost | LightGBM | rtdl_FTTransformer | rtdl_MLP | TabPFNModel |
| ---: | --- | --- | --- | --- | --- | --- | --- |
| 7 | `audiology` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 10 | `lymph` | — | — | — | — | — | — |
| 11 | `balance-scale` | — | — | — | — | — | — |
| 14 | `mfeat-fourier` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 22 | `mfeat-zernike` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 25 | `colic` | — | — | — | — | — | — |
| 29 | `credit-approval` | — | — | — | — | — | — |
| 31 | `credit-g` | — | — | — | — | — | — |
| 45 | `splice` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 50 | `heart-h` | — | — | — | — | — | — |
| 53 | `vehicle` | — | — | — | — | — | — |
| 219 | `electricity` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 3561 | `profb` | — | — | — | — | — | — |
| 3711 | `elevators` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 3797 | `socmob` | — | — | — | — | — | — |
| 3896 | `ada_agnostic` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 3917 | `kc1` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 9890 | `poker-hand` | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 9910 | `Bioresponse` | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 9952 | `phoneme` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 9956 | `one-hundred-plants-texture` | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 9957 | `qsar-biodeg` | — | — | — | — | — | — |
| 9977 | `nomao` | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 9981 | `cnae-9` | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 14964 | `artificial-characters` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 14969 | `GesturePhaseSegmentationProcessed` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 146065 | `monks-problems-2` | — | — | — | — | — | — |
| 146606 | `higgs` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 146607 | `SpeedDating` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 146818 | `Australian` | — | — | — | — | — | — |
| 167119 | `jungle_chess_2pcs_raw_endgame_complete` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 168335 | `MiniBooNE` | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 168337 | `guillermo` | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 168911 | `jasmine` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 189354 | `airlines` | — | — | — | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |
| 189356 | `albert` | — | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | — | absent 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 |

## Distinct hyperparameter sources per fold

Each cell lists ten counts in fold order `0` through `9`. The value `0` means there is no nonempty source label for that fold in the release. The counts describe recorded labels. Failed or omitted trials can be absent.

- Six-label matrix histogram (distinct source count → fold cells): 0 → 360, 3 → 10, 5 → 10, 6 → 10, 7 → 10, 9 → 10, 12 → 20, 15 → 10, 23 → 10, 25 → 10, 29 → 10, 30 → 1690.
- Cells containing exactly `default` and `random_1_s0` through `random_29_s0`: **1,690/2,160**.

| OpenML task | Upstream dataset name | XGBoost | CatBoost | LightGBM | rtdl_FTTransformer | rtdl_MLP | TabPFNModel |
| ---: | --- | --- | --- | --- | --- | --- | --- |
| 7 | `audiology` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 10 | `lymph` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 |
| 11 | `balance-scale` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 |
| 14 | `mfeat-fourier` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 22 | `mfeat-zernike` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 25 | `colic` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 |
| 29 | `credit-approval` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 |
| 31 | `credit-g` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 |
| 45 | `splice` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 50 | `heart-h` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 |
| 53 | `vehicle` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 |
| 219 | `electricity` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 12, 12, 12, 12, 12, 12, 12, 12, 12, 12 | 25, 25, 25, 25, 25, 25, 25, 25, 25, 25 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 3561 | `profb` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 |
| 3711 | `elevators` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 3797 | `socmob` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 |
| 3896 | `ada_agnostic` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 3917 | `kc1` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 9890 | `poker-hand` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 | 6, 6, 6, 6, 6, 6, 6, 6, 6, 6 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 9910 | `Bioresponse` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 9952 | `phoneme` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 9956 | `one-hundred-plants-texture` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 9957 | `qsar-biodeg` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 |
| 9977 | `nomao` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 9981 | `cnae-9` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 14964 | `artificial-characters` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 14969 | `GesturePhaseSegmentationProcessed` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 146065 | `monks-problems-2` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 |
| 146606 | `higgs` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 5, 5, 5, 5, 5, 5, 5, 5, 5, 5 | 23, 23, 23, 23, 23, 23, 23, 23, 23, 23 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 146607 | `SpeedDating` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 29, 29, 29, 29, 29, 29, 29, 29, 29, 29 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 146818 | `Australian` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 |
| 167119 | `jungle_chess_2pcs_raw_endgame_complete` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 12, 12, 12, 12, 12, 12, 12, 12, 12, 12 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 168335 | `MiniBooNE` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 | 15, 15, 15, 15, 15, 15, 15, 15, 15, 15 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 168337 | `guillermo` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 168911 | `jasmine` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 189354 | `airlines` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 3, 3, 3, 3, 3, 3, 3, 3, 3, 3 | 7, 7, 7, 7, 7, 7, 7, 7, 7, 7 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |
| 189356 | `albert` | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 30, 30, 30, 30, 30, 30, 30, 30, 30, 30 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 | 9, 9, 9, 9, 9, 9, 9, 9, 9, 9 | 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 |

## Observed cells with fewer than 30 hyperparameter sources

Folds with the same count are grouped within each model and task. This table includes both MLP labels. Folds with no CSV row appear in the missing-fold matrix instead.

| Algorithm label | OpenML task | Affected folds | Distinct source labels |
| --- | ---: | --- | ---: |
| `MLP` | 219 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 28 |
| `MLP` | 9890 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 6 |
| `MLP` | 146606 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 20 |
| `MLP` | 167119 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 28 |
| `MLP` | 168335 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 14 |
| `MLP` | 189354 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 6 |
| `MLP` | 189356 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 7 |
| `rtdl_FTTransformer` | 219 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 12 |
| `rtdl_FTTransformer` | 146606 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 5 |
| `rtdl_FTTransformer` | 146607 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 29 |
| `rtdl_FTTransformer` | 167119 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 12 |
| `rtdl_FTTransformer` | 189354 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 3 |
| `rtdl_MLP` | 219 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 25 |
| `rtdl_MLP` | 9890 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 6 |
| `rtdl_MLP` | 146606 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 23 |
| `rtdl_MLP` | 168335 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 15 |
| `rtdl_MLP` | 189354 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 7 |
| `rtdl_MLP` | 189356 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 | 9 |


## Task and fold mapping checks

Match `openml__<dataset>__<task ID>` by its numeric task suffix. Check that `dataset_fold_id` repeats the exact dataset label and ends with `__fold_<0–9>`. The dataset name column above is from the pinned task manifest.

- CSV rows without a mappable OpenML task suffix: 0.
- Rows for audited hard-task algorithms with inconsistent fold labels: 0.

## Relation to arXiv v4

- [Tables 1 and 2](https://arxiv.org/html/2305.02997v4#S2) show normalized accuracy. They aggregate over 98 datasets and 57 datasets with at most 1,250 instances, respectively.
- [Table 4](https://arxiv.org/html/2305.02997v4#S3) defines the 36 hard tasks and gives the paper's top-three labels. [Table 23](https://arxiv.org/html/2305.02997v4#A5.T23) reports normalized log loss across this benchmark suite with incomplete model coverage. It reports TabPFN* and distinguishes MLP-rtdl from MLP.
- [Tables 19 and 20](https://arxiv.org/html/2305.02997v4#A4) report additional comparisons on the same 36 tasks for quantile scaling and HPO, respectively.
- The CSV coverage matrix does not establish that its rows reproduce any published aggregate. Exact table membership, trial selection, algorithm variants and normalization need separate evidence.
