# LightGBM learning rates in the random search

Published CSV SHA-256 `2311f47ec82d9b49aa0026e907faaf3802f3d5063183709eae5a613a78df5f08`. Upstream code at `dd2f32cee8c404b30f61efa55577572c6680ab99`.

The pinned samplers give these ranges for the 29 random trials (`hparam_seed` 0):

- LightGBM `learning_rate`: 0.03171 to 23.68
- XGBoost `eta`: maximum 0.2772
- CatBoost `learning_rate`: maximum 0.2781

The published LightGBM results contain 47540 random-trial rows over 1640 classification dataset folds.

| Learning rate | Trials | Rows | Mean validation accuracy | Mean within-fold percentile rank |
| --- | ---: | ---: | ---: | ---: |
| ≤ 0.3 | 12 | 19660 | 0.8321 | 0.656 |
| 0.3–3 | 6 | 9840 | 0.8264 | 0.619 |
| > 3 | 11 | 18040 | 0.7551 | 0.311 |

| Trial | Learning rate |
| ---: | ---: |
| 1 | 0.2422 |
| 2 | 0.6069 |
| 3 | 1.022 |
| 4 | 4.184 |
| 5 | 17.1 |
| 6 | 0.04001 |
| 7 | 4.441 |
| 8 | 1.174 |
| 9 | 0.07562 |
| 10 | 5.291 |
| 11 | 4.487 |
| 12 | 1.198 |
| 13 | 23.68 |
| 14 | 0.03171 |
| 15 | 0.3645 |
| 16 | 0.04111 |
| 17 | 0.04795 |
| 18 | 0.1054 |
| 19 | 0.0779 |
| 20 | 8.407 |
| 21 | 0.03483 |
| 22 | 11.34 |
| 23 | 0.211 |
| 24 | 0.1372 |
| 25 | 0.1084 |
| 26 | 6.995 |
| 27 | 12.05 |
| 28 | 0.4676 |
| 29 | 5.846 |
