# Development
Backend (Python 3.11+, PostgreSQL): `cd backend && pip install -r requirements.txt && alembic upgrade head && uvicorn app.main:app --reload`, and `python -m app.tasks.worker` in a second terminal. Set `DATABASE_URL`.

Frontend (Node 22): `cd frontend && npm ci && npm run dev`

Tests: `sh scripts/test.sh`. PostgreSQL test: `TEST_DATABASE_URL=... pytest tests_integration` (drops all tables). Live stack: `sh tests/smoke.sh`.

New migration: `alembic revision --autogenerate -m "change"`.
