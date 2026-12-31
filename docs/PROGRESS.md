# Progress and decisions
- [x] Phase 1: setup, schema, migration, URL validation, analyze/list/get/status API
- [x] Phase 2: GitHub client (rate limit, backoff, optional token), safe clone, size limits, git history, worker
- [x] Phase 3: Tree-sitter parsing, NetworkX graph, importance score
- [x] Phase 4: co-change, technical debt, expertise
- [x] Phase 5: timeline, insights, remaining APIs, synthetic demo data
- [x] Phase 6: Next.js frontend (9 pages), frontend Dockerfile
- [x] Phase 7: tests (incl. PostgreSQL integration, Vitest), scripts/, docs, final ZIP

Decisions: job queue is the analysis_jobs table polled by a worker (no Redis);
results are scoped per job, commit history per repository; never execute repository code.
Ingestion: merge commits skipped, renames = delete + add, history capped by max_commits.

Phase 6a done: landing, status, overview, dependency graph, files. 6b left: debt, co-change, developers, timeline pages.
