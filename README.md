# TabZilla Subset Reproduction

This project prepares an independent desktop reproduction of selected results from *When Do Neural Nets Outperform Boosted Trees on Tabular Data?* The initial scope is a candidate subset of 8–12 tasks from the 36-task benchmark. The protocol audit and local pilot will determine the final subset and model coverage. [Paper, arXiv v4](https://arxiv.org/html/2305.02997v4) · [Authors’ repository](https://github.com/naszilla/tabzilla)

## Current status

Stage 1 records the scope, source checks, and acceptance criteria. The comparison target, exact dataset selection, and Windows environment are pending. There are no experiment results or rerun commands yet.

| Document | Purpose |
| --- | --- |
| [Reproduction plan](docs/reproduction-plan.md) | Defines the acceptance criteria and sequence of work. |
| [Stage 1 record](docs/stages/01-preparation.md) | Identifies the source revision and records decisions and open questions. |
| [AI assistance](AI_USAGE.md) | Records which work the author did and which work used AI assistance. |

## Next milestone

Audit the paper version and its published result artifacts. Resolve the exact split, preprocessing, metric, and hyperparameter-selection rules before choosing the final comparison or installing experiment dependencies.
