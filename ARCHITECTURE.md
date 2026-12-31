# Architecture
`api/routes` handle HTTP, `services` hold algorithms, `tasks/worker.py` runs jobs. The job queue is the `analysis_jobs` table (no Redis: fewer moving parts, one worker). Results are per job; history is per repository.

Status: pending, cloning, parsing, analyzing, computing_metrics, completed or failed. Repository code is never executed; symlinks are disabled.

## Dependency analysis
Tree-sitter extracts imports (Python, JS, TS, Java, C++), resolved to repository files. NetworkX gives degree, betweenness (sampled above 500 files), PageRank and strongly connected components.

## File importance
100 × Σ weight × value/repo max: dependents .20, transitive dependents .20, changes .20, PageRank .15, authors .10, betweenness .10, outgoing .05. Changes and authors are log-scaled.

## Technical debt
Weighted measured values: complexity .20, changes .18, coupling .15, recent changes .12, centrality .10, size .10, long functions .10, cycle .05. Low <25, moderate <50, high <75, critical above. A heuristic.

## Co-change
Jaccard: shared / (A + B − shared); at least 2 shared; commits over 30 files ignored. Correlation only.

## Expertise
Changes of 3+ lines, halving every 180 days. Leaderboard: .6 decayed expertise, .2 changes, .2 files. Knowledge risk: exactly one recent contributor with 3+ changes. An estimate from contributions, not knowledge.

## Change impact prediction
score = 0.7 x share of the file's commits that also changed the candidate + 0.3 x dependency closeness
(direct 1, two hops 0.5). A heuristic, not a trained ML model. Evaluation: learn from the oldest 80% of
commits, measure recall@5 on the newest 20% against three baselines. Caveat: dependencies come from the
latest code, which slightly favours the dependency-based methods.

## Predictions
Bug hotspots: logistic regression (changes, authors, past fixes, recent changes); fixes are found by commit message,
so labels are noisy. Trained on one time window, tested on the next (precision@10). Candidates are current source files.
Onboarding: top 10 important files, dependencies first. Parse cache: keyed by content hash; only parsing is incremental.
