# AI Assistance

This file records who did what in this repository. It is updated whenever the division of work changes. If a line below does not hold for a stage, that stage's record in `docs/stages/` says so.

## Done by the author

- **Research decisions**: the reproduction scope, the comparison target, the dataset selection rules (fixed before any result is inspected), and every deviation from the original protocol.
- **Experiments**: installing the environment, launching every run whose output is stored in `results/raw/` on the author's own machine, and handling failed runs.
- **Verification**: checking each protocol claim against the cited paper section and upstream source line, and running all code before it is committed.
- **Interpretation**: the conclusions of the report and the explanation of each deviation.
- **Publication**: reviewing every staged diff, committing, and pushing.

## Done with AI assistance

- **Codex** drafted the Stage 1 planning documents and the first source checks. From Stage 2 it drafts inspection scripts for the original result artifacts and cross-checks Claude's drafts against their cited sources.
- **Claude** reviewed the Stage 1 files before the first commit and applied the review fixes. From Stage 2 it drafts the protocol audit, code and English text, proposes options with reasons for research decisions, and cross-checks Codex's drafts.
- In every stage, the author reviews, runs, and edits these drafts. Disagreements between the two drafts are settled by the author.
- **Doubao** drafted the project's acceptance standards and audits the plan against them.

## Numbers

Every reported value is produced by scripts in this repository and written to `results/raw/`. No number is typed in by hand. Stage 1 contains no runs, measurements, or results.
