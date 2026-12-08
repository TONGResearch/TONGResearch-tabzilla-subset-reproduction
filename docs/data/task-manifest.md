# TabZilla Task Manifest

Applies [the task selection rule](../dataset-selection.md) to the frozen [OpenML study 379](https://api.openml.org/api/v1/json/study/379) and the published CSV's task, model, fold and source labels.

- Eligible at the initial 5,000-instance limit: 16.
- Applied instance limit: 5,000. Input feature limit: 64.
- Deviation from the initial instance limit: no.
- Eligible task IDs: 10, 11, 22, 25, 29, 31, 45, 50, 53, 3561, 3797, 3896, 3917, 9957, 146065, 146818.
- Selected task IDs in selection order: 25, 10, 29, 11, 31, 22, 50, 45, 3561, 53, 3797, 3896.
- Selected tasks with separate raw `TabPFNModel` coverage: 10, 11, 25, 29, 31, 50, 53, 3561, 3797.

| Task | Dataset | Dataset ID/version | Classes | Instances | OpenML features | Input features | R1 Suite | R2 Coverage | R3 Exact search | R4 Size | R5 Selected | R6 Separate TabPFN |
| ---: | --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- |
| [7](https://api.openml.org/api/v1/json/task/7) | audiology | [7](https://api.openml.org/api/v1/json/data/7) / 1 | 24 | 226 | 70 | 69 | yes | yes | yes | no | no | no |
| [10](https://api.openml.org/api/v1/json/task/10) | lymph | [10](https://api.openml.org/api/v1/json/data/10) / 1 | 4 | 148 | 19 | 18 | yes | yes | yes | yes | yes | yes |
| [11](https://api.openml.org/api/v1/json/task/11) | balance-scale | [11](https://api.openml.org/api/v1/json/data/11) / 1 | 3 | 625 | 5 | 4 | yes | yes | yes | yes | yes | yes |
| [14](https://api.openml.org/api/v1/json/task/14) | mfeat-fourier | [14](https://api.openml.org/api/v1/json/data/14) / 1 | 10 | 2000 | 77 | 76 | yes | yes | yes | no | no | no |
| [22](https://api.openml.org/api/v1/json/task/22) | mfeat-zernike | [22](https://api.openml.org/api/v1/json/data/22) / 1 | 10 | 2000 | 48 | 47 | yes | yes | yes | yes | yes | no |
| [25](https://api.openml.org/api/v1/json/task/25) | colic | [25](https://api.openml.org/api/v1/json/data/25) / 1 | 2 | 368 | 27 | 26 | yes | yes | yes | yes | yes | yes |
| [29](https://api.openml.org/api/v1/json/task/29) | credit-approval | [29](https://api.openml.org/api/v1/json/data/29) / 1 | 2 | 690 | 16 | 15 | yes | yes | yes | yes | yes | yes |
| [31](https://api.openml.org/api/v1/json/task/31) | credit-g | [31](https://api.openml.org/api/v1/json/data/31) / 1 | 2 | 1000 | 21 | 20 | yes | yes | yes | yes | yes | yes |
| [45](https://api.openml.org/api/v1/json/task/45) | splice | [46](https://api.openml.org/api/v1/json/data/46) / 1 | 3 | 3190 | 61 | 60 | yes | yes | yes | yes | yes | no |
| [50](https://api.openml.org/api/v1/json/task/50) | heart-h | [51](https://api.openml.org/api/v1/json/data/51) / 1 | 2 | 294 | 14 | 13 | yes | yes | yes | yes | yes | yes |
| [53](https://api.openml.org/api/v1/json/task/53) | vehicle | [54](https://api.openml.org/api/v1/json/data/54) / 1 | 4 | 846 | 19 | 18 | yes | yes | yes | yes | yes | yes |
| [219](https://api.openml.org/api/v1/json/task/219) | electricity | [151](https://api.openml.org/api/v1/json/data/151) / 1 | 2 | 45312 | 9 | 8 | yes | yes | no | no | no | no |
| [3561](https://api.openml.org/api/v1/json/task/3561) | profb | [470](https://api.openml.org/api/v1/json/data/470) / 1 | 2 | 672 | 10 | 9 | yes | yes | yes | yes | yes | yes |
| [3711](https://api.openml.org/api/v1/json/task/3711) | elevators | [846](https://api.openml.org/api/v1/json/data/846) / 2 | 2 | 16599 | 19 | 18 | yes | yes | yes | no | no | no |
| [3797](https://api.openml.org/api/v1/json/task/3797) | socmob | [934](https://api.openml.org/api/v1/json/data/934) / 2 | 2 | 1156 | 6 | 5 | yes | yes | yes | yes | yes | yes |
| [3896](https://api.openml.org/api/v1/json/task/3896) | ada_agnostic | [1043](https://api.openml.org/api/v1/json/data/1043) / 1 | 2 | 4562 | 49 | 48 | yes | yes | yes | yes | yes | no |
| [3917](https://api.openml.org/api/v1/json/task/3917) | kc1 | [1067](https://api.openml.org/api/v1/json/data/1067) / 1 | 2 | 2109 | 22 | 21 | yes | yes | yes | yes | no | no |
| [9890](https://api.openml.org/api/v1/json/task/9890) | poker-hand | [1567](https://api.openml.org/api/v1/json/data/1567) / 1 | 10 | 1025009 | 11 | 10 | yes | no | no | no | no | no |
| [9910](https://api.openml.org/api/v1/json/task/9910) | Bioresponse | [4134](https://api.openml.org/api/v1/json/data/4134) / 1 | 2 | 3751 | 1777 | 1776 | yes | no | no | no | no | no |
| [9952](https://api.openml.org/api/v1/json/task/9952) | phoneme | [1489](https://api.openml.org/api/v1/json/data/1489) / 1 | 2 | 5404 | 6 | 5 | yes | yes | yes | no | no | no |
| [9956](https://api.openml.org/api/v1/json/task/9956) | one-hundred-plants-texture | [1493](https://api.openml.org/api/v1/json/data/1493) / 1 | 100 | 1599 | 65 | 64 | yes | no | no | yes | no | no |
| [9957](https://api.openml.org/api/v1/json/task/9957) | qsar-biodeg | [1494](https://api.openml.org/api/v1/json/data/1494) / 1 | 2 | 1055 | 42 | 41 | yes | yes | yes | yes | no | no |
| [9977](https://api.openml.org/api/v1/json/task/9977) | nomao | [1486](https://api.openml.org/api/v1/json/data/1486) / 1 | 2 | 34465 | 119 | 118 | yes | no | no | no | no | no |
| [9981](https://api.openml.org/api/v1/json/task/9981) | cnae-9 | [1468](https://api.openml.org/api/v1/json/data/1468) / 1 | 9 | 1080 | 857 | 856 | yes | no | no | no | no | no |
| [14964](https://api.openml.org/api/v1/json/task/14964) | artificial-characters | [1459](https://api.openml.org/api/v1/json/data/1459) / 1 | 10 | 10218 | 8 | 7 | yes | yes | yes | no | no | no |
| [14969](https://api.openml.org/api/v1/json/task/14969) | GesturePhaseSegmentationProcessed | [4538](https://api.openml.org/api/v1/json/data/4538) / 1 | 5 | 9873 | 33 | 32 | yes | yes | yes | no | no | no |
| [146065](https://api.openml.org/api/v1/json/task/146065) | monks-problems-2 | [334](https://api.openml.org/api/v1/json/data/334) / 1 | 2 | 601 | 7 | 6 | yes | yes | yes | yes | no | no |
| [146606](https://api.openml.org/api/v1/json/task/146606) | higgs | [23512](https://api.openml.org/api/v1/json/data/23512) / 2 | 2 | 98050 | 29 | 28 | yes | yes | no | no | no | no |
| [146607](https://api.openml.org/api/v1/json/task/146607) | SpeedDating | [40536](https://api.openml.org/api/v1/json/data/40536) / 1 | 2 | 8378 | 121 | 120 | yes | yes | no | no | no | no |
| [146818](https://api.openml.org/api/v1/json/task/146818) | Australian | [40981](https://api.openml.org/api/v1/json/data/40981) / 4 | 2 | 690 | 15 | 14 | yes | yes | yes | yes | no | no |
| [167119](https://api.openml.org/api/v1/json/task/167119) | jungle_chess_2pcs_raw_endgame_complete | [41027](https://api.openml.org/api/v1/json/data/41027) / 1 | 3 | 44819 | 7 | 6 | yes | yes | no | no | no | no |
| [168335](https://api.openml.org/api/v1/json/task/168335) | MiniBooNE | [41150](https://api.openml.org/api/v1/json/data/41150) / 1 | 2 | 130064 | 51 | 50 | yes | no | no | no | no | no |
| [168337](https://api.openml.org/api/v1/json/task/168337) | guillermo | [41159](https://api.openml.org/api/v1/json/data/41159) / 1 | 2 | 20000 | 4297 | 4296 | yes | no | no | no | no | no |
| [168911](https://api.openml.org/api/v1/json/task/168911) | jasmine | [41143](https://api.openml.org/api/v1/json/data/41143) / 1 | 2 | 2984 | 145 | 144 | yes | yes | yes | no | no | no |
| [189354](https://api.openml.org/api/v1/json/task/189354) | airlines | [1169](https://api.openml.org/api/v1/json/data/1169) / 1 | 2 | 539383 | 8 | 7 | yes | yes | no | no | no | no |
| [189356](https://api.openml.org/api/v1/json/task/189356) | albert | [41147](https://api.openml.org/api/v1/json/data/41147) / 1 | 2 | 425240 | 79 | 78 | yes | no | no | no | no | no |

Per-model missing or mismatched folds and exact dataset metadata are recorded in the [JSON manifest](task-manifest.json).
