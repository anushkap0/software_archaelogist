# API
Interactive schema: `/docs`. Errors are `{"detail": ...}`: 404 unknown, 409 no finished analysis, 422 invalid input.

| Method and path | Notes |
|---|---|
| POST /api/repositories/analyze | `{"url"}`; 202 with job |
| POST /api/demo/load | synthetic repository |
| GET /api/repositories | limit, offset |
| GET /api/repositories/{id} | metadata; also /status, /overview |
| GET …/{id}/files, /importance | search, limit, offset |
| GET …/{id}/dependencies | language, limit |
| GET …/{id}/cochange | limit |
| GET …/{id}/technical-debt | limit, offset |
| GET …/{id}/contributors, /insights | |
| GET …/{id}/timeline | start, end, limit, offset |
| GET …/{id}/commits/{sha} | files in a commit |
| GET /api/files/{id} | score explanation and links |
| GET /health | database check |
