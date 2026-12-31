from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, aliased
from app.api.routes.files import latest_job
from app.core.database import get_db
from app.models import CochangeRelationship as Pair, Contributor, ContributorFileActivity as Activity, File, TechnicalDebtMetric as Debt
from app.services.contributor_service import summarize

router = APIRouter(prefix="/api/repositories/{repository_id}", tags=["intelligence"])

@router.get("/cochange")
def cochange(repository_id: int, limit: int = Query(50, ge=1, le=500), db: Session = Depends(get_db)):
    a, b = aliased(File), aliased(File)
    q = (select(a.id, a.path, b.id, b.path, Pair.shared_commits, Pair.score)
         .join(a, a.id == Pair.file_a_id).join(b, b.id == Pair.file_b_id)
         .where(a.job_id == latest_job(db, repository_id))
         .order_by(Pair.score.desc(), Pair.shared_commits.desc()).limit(limit))
    pairs = [dict(a_id=i, a=p, b_id=j, b=r, shared_commits=n, score=s,
                  cross_module=p.rsplit("/", 1)[0] != r.rsplit("/", 1)[0],
                  refactor_candidate=s >= 0.6 and n >= 5) for i, p, j, r, n, s in db.execute(q)]
    return {"pairs": pairs}

@router.get("/technical-debt")
def debt(repository_id: int, limit: int = Query(50, ge=1, le=500), offset: int = Query(0, ge=0),
         db: Session = Depends(get_db)):
    job = latest_job(db, repository_id)
    base = select(File.id, File.path, Debt.score, Debt.risk, Debt.factors).join(Debt, Debt.file_id == File.id).where(File.job_id == job)
    counts = dict(db.execute(select(Debt.risk, func.count()).join(File, File.id == Debt.file_id)
                             .where(File.job_id == job).group_by(Debt.risk)).all())
    average = db.scalar(select(func.avg(Debt.score)).join(File, File.id == Debt.file_id).where(File.job_id == job))
    items = db.execute(base.order_by(Debt.score.desc(), File.path).limit(limit).offset(offset))
    return {"average": round(average or 0, 2), "risk_counts": counts, "note": "Heuristic ranking from measured metrics",
            "items": [dict(r._mapping) for r in items]}

@router.get("/contributors")
def contributors(repository_id: int, db: Session = Depends(get_db)):
    job = latest_job(db, repository_id)
    rows = db.execute(select(File.path, Activity.contributor_id, Activity.changes, Activity.last_changed_at,
                             Activity.expertise).join(File, File.id == Activity.file_id).where(File.job_id == job)).all()
    board, ownership = summarize(rows, max((r[3] for r in rows), default=None))
    names = dict(db.execute(select(Contributor.id, Contributor.name).where(Contributor.repository_id == repository_id)).all())
    for person in board:
        person["name"] = names.get(person["contributor_id"])
    return {"note": "Contribution-based expertise estimation, not a measure of actual knowledge",
            "leaderboard": board, "modules": ownership}
