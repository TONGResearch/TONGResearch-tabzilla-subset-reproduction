# Stage 1 Preparation Record

Date 2026-12-06, UTC+08:00. The project owner asked for the desktop reproduction to be recorded in verifiable steps. The initial work defines what later comparisons must establish and records the upstream sources already checked.

## What was checked

| Item | Observation | Evidence |
| --- | --- | --- |
| Cross-validation | The paper reports ten folds. The upstream generic helper also uses ten folds and takes the next fold for validation. The split path for individual OpenML tasks still needs to be traced. | [Paper §2](https://arxiv.org/html/2305.02997v4#S2), [generic split helper](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/tabzilla_preprocessor_utils.py) |
| Search budget | The paper’s main setup allows up to 30 configurations, including the default. The inspected YAML sets `n_random_trials: 30` and `n_opt_trials: 0`. The counter and executed settings still need to be checked. | [Paper §2](https://arxiv.org/html/2305.02997v4#S2), [experiment configuration](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/tabzilla_experiment_config.yml) |
| Normalized scores | The paper describes 0–1 scaling after selecting hyperparameters. The order of operations, reference population, and treatment of missing or constant groups are open. | [Paper §2](https://arxiv.org/html/2305.02997v4#S2) |

The arXiv v4 text and upstream revision `dd2f32cee8c404b30f61efa55577572c6680ab99` are the preparation references. The relationship between that revision, the conference paper, and the published raw results is a question for the protocol audit. [Inspected upstream revision](https://github.com/naszilla/tabzilla/commit/dd2f32cee8c404b30f61efa55577572c6680ab99)

## Planning correction

The initial workload note used five cross-validation folds. Source inspection corrected the workload assumption to ten folds. This doubles the fit count in estimates that hold the other factors fixed. The correction affects planning only. The exact OpenML split indices and the path that produces them remain audit items. [Paper §2](https://arxiv.org/html/2305.02997v4#S2) · [Generic split helper](https://github.com/naszilla/tabzilla/blob/dd2f32cee8c404b30f61efa55577572c6680ab99/TabZilla/tabzilla_preprocessor_utils.py)

## Rationale and pending decisions

Use the candidate subset to make the work feasible on one machine and to preserve a testable comparison. Freeze the task eligibility rules and the reference model population before inspecting the chosen results. Both choices can affect aggregate conclusions.

Stage 2 needs to establish the paper version and original result artifact, actual OpenML split path, normalization implementation, executed search budget, and historical TabPFN settings. Record source conflicts explicitly. Environment checks, resource measurements, and experiment runs are pending.
