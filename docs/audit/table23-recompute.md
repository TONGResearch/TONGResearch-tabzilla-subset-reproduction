# Table 23 Recompute

- Published-results CSV: 362,914,885 bytes, SHA256 `2311f47ec82d9b49aa0026e907faaf3802f3d5063183709eae5a613a78df5f08`.
- Paper HTML (arXiv v4): 637,105 bytes, SHA256 `2d696140fc71c73f1a49b82dcf522e816bd9fbf352b9a48728b359b3fccd29d0`. Table A5.T23 parsed: 19 algorithms.
- Method: upstream Path 2 on `Log Loss`. [selection](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/results_viz/analysis_utils.py#L129-L153) · [aggregation](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/results_viz/1-aggregate-results.ipynb?plain=1#L448-L495) · [rank table](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/results_viz/2-performance-rankings.ipynb?plain=1#L39-L49)
- A value matches when it equals the published value after rounding to the published precision. Train time is not compared.

## Match count by reference population

Each cell: algorithms matching / algorithms compared (largest absolute difference).

| Population | rank_min | rank_max | rank_mean | rank_median | ll_mean | ll_median | std_mean | std_median |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A: all classification labels; no default copies | 16/19 (1.00) | 2/19 (5.00) | 2/19 (1.46) | 9/19 (1.00) | 8/19 (0.10) | 10/19 (0.04) | 13/19 (0.06) | 14/19 (0.10) |
| A: all classification labels; with default copies | 11/19 (4.00) | 0/19 (21.00) | 0/19 (12.97) | 0/19 (13.00) | 0/19 (0.43) | 0/19 (0.48) | 0/19 (0.26) | 0/19 (0.14) |
| B: without NAM, DeepFM, TabTransformer; no default copies | 17/19 (1.00) | 15/19 (7.00) | 0/19 (1.87) | 9/19 (1.00) | 17/19 (0.10) | 18/19 (0.07) | 18/19 (0.06) | 18/19 (0.11) |
| B: without NAM, DeepFM, TabTransformer; with default copies | 12/19 (4.00) | 0/19 (15.00) | 0/19 (10.46) | 0/19 (11.00) | 0/19 (0.43) | 0/19 (0.48) | 0/19 (0.26) | 0/19 (0.14) |

## Per-algorithm values, best-matching population: B: without NAM, DeepFM, TabTransformer; no default copies

Published value / recomputed value.

| Algorithm | tasks | rank_min | rank_max | rank_mean | rank_median | ll_mean | ll_median | std_mean | std_median |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| XGBoost | 36 | 1.00 / 1.00 | 15.00 / 15.00 | 3.69 / 3.56 | 2.00 / 2.00 | 0.07 / 0.07 | 0.04 / 0.04 | 0.11 / 0.11 | 0.06 / 0.06 |
| CatBoost | 35 | 1.00 / 1.00 | 13.00 / 13.00 | 4.14 / 3.97 | 3.00 / 3.00 | 0.09 / 0.09 | 0.06 / 0.06 | 0.11 / 0.11 | 0.07 / 0.07 |
| TabPFN | 12 | 1.00 / 1.00 | 13.00 / 6.00 | 5.29 / 3.42 | 4.00 / 3.50 | 0.19 / 0.09 | 0.13 / 0.06 | 0.11 / 0.17 | 0.07 / 0.18 |
| LightGBM | 32 | 1.00 / 1.00 | 15.00 / 15.00 | 6.62 / 6.44 | 6.50 / 5.50 | 0.14 / 0.14 | 0.09 / 0.09 | 0.20 / 0.20 | 0.09 / 0.09 |
| ResNet | 35 | 1.00 / 1.00 | 14.00 / 14.00 | 6.77 / 6.37 | 6.00 / 6.00 | 0.20 / 0.20 | 0.17 / 0.17 | 0.13 / 0.13 | 0.08 / 0.08 |
| SAINT | 27 | 1.00 / 1.00 | 18.00 / 18.00 | 7.00 / 6.67 | 6.00 / 6.00 | 0.20 / 0.20 | 0.15 / 0.15 | 0.12 / 0.12 | 0.08 / 0.08 |
| DANet | 27 | 2.00 / 2.00 | 16.00 / 16.00 | 8.04 / 7.67 | 8.00 / 7.00 | 0.19 / 0.19 | 0.16 / 0.16 | 0.15 / 0.15 | 0.11 / 0.11 |
| FTTransformer | 29 | 2.00 / 2.00 | 15.00 / 14.00 | 8.24 / 7.93 | 8.00 / 7.00 | 0.25 / 0.25 | 0.20 / 0.20 | 0.13 / 0.13 | 0.12 / 0.12 |
| MLP-rtdl | 36 | 2.00 / 2.00 | 19.00 / 19.00 | 9.42 / 9.03 | 8.00 / 8.00 | 0.37 / 0.37 | 0.25 / 0.25 | 0.16 / 0.16 | 0.13 / 0.13 |
| RandomForest | 35 | 2.00 / 2.00 | 17.00 / 17.00 | 9.43 / 9.09 | 9.00 / 8.00 | 0.29 / 0.29 | 0.28 / 0.28 | 0.23 / 0.23 | 0.09 / 0.09 |
| SVM | 29 | 1.00 / 1.00 | 18.00 / 17.00 | 10.00 / 9.59 | 10.00 / 10.00 | 0.30 / 0.30 | 0.22 / 0.22 | 0.14 / 0.14 | 0.08 / 0.08 |
| STG | 31 | 1.00 / 1.00 | 18.00 / 18.00 | 10.29 / 9.84 | 11.00 / 10.00 | 0.33 / 0.33 | 0.26 / 0.26 | 0.11 / 0.11 | 0.06 / 0.06 |
| TabNet | 33 | 1.00 / 1.00 | 19.00 / 19.00 | 11.03 / 10.70 | 10.00 / 10.00 | 0.39 / 0.39 | 0.29 / 0.29 | 0.28 / 0.28 | 0.11 / 0.11 |
| NODE | 30 | 6.00 / 6.00 | 17.00 / 16.00 | 11.40 / 11.03 | 11.00 / 10.50 | 0.38 / 0.38 | 0.35 / 0.35 | 0.08 / 0.08 | 0.07 / 0.07 |
| MLP | 36 | 3.00 / 3.00 | 18.00 / 18.00 | 11.42 / 11.00 | 11.50 / 11.00 | 0.45 / 0.44 | 0.39 / 0.39 | 0.15 / 0.15 | 0.14 / 0.14 |
| LinearModel | 34 | 4.00 / 4.00 | 19.00 / 19.00 | 11.68 / 11.12 | 11.50 / 11.50 | 0.48 / 0.48 | 0.39 / 0.39 | 0.12 / 0.12 | 0.07 / 0.07 |
| VIME | 32 | 5.00 / 4.00 | 18.00 / 18.00 | 13.91 / 13.38 | 15.00 / 15.00 | 0.51 / 0.51 | 0.48 / 0.48 | 0.09 / 0.09 | 0.08 / 0.08 |
| DecisionTree | 35 | 6.00 / 6.00 | 19.00 / 19.00 | 14.26 / 13.74 | 16.00 / 15.00 | 0.63 / 0.63 | 0.62 / 0.62 | 0.39 / 0.39 | 0.22 / 0.22 |
| KNN | 33 | 4.00 / 3.00 | 19.00 / 19.00 | 15.42 / 14.91 | 17.00 / 16.00 | 0.71 / 0.71 | 0.74 / 0.74 | 0.36 / 0.36 | 0.21 / 0.21 |

- Published algorithms absent from the CSV after name mapping: none.
- `TabPFN` in the CSV is `TabPFNModel`; the paper's `TabPFN∗` is compared against it only as a label match. Whether they are the same configuration is item B3 of the protocol audit.
