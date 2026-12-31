#!/bin/sh
# Run against a started stack: sh tests/smoke.sh
set -e
API=${API:-http://localhost:8000}
curl -fsS $API/health
ID=$(curl -fsS -X POST $API/api/demo/load | sed "s/.*\"id\":\([0-9]*\).*/\1/")
for p in overview dependencies cochange technical-debt contributors timeline insights; do
  curl -fsS -o /dev/null "$API/api/repositories/$ID/$p" && echo "ok $p"
done
