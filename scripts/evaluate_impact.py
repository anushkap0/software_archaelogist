"""Usage (from backend/): PYTHONPATH=. python ../scripts/evaluate_impact.py REPOSITORY_ID"""
import sys
from app.api.routes.impact import impact_evaluation
from app.core.database import SessionLocal

with SessionLocal() as db:
    print(impact_evaluation(int(sys.argv[1]), db=db))
