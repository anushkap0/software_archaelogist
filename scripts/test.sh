#!/bin/sh
set -e
cd "$(dirname "$0")/.."
(cd backend && python -m pytest -q)
(cd frontend && npm ci && npm test)
