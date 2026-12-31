from collections import Counter
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.routes.files import latest_job
from app.core.database import get_db
from app.models import ArchitectureInsight as Insight, Commit, CommitFile, Contributor, RepositorySnapshot as Snap
from app.schemas.repository import RepositoryOut
from app.services import demo_service

router = APIRouter(prefix="/api", tags=["history"])

@router.post("/demo/load", response_model=RepositoryOut)
def load_demo(db: Session = Depends(get_db)):
    return demo_service.load(db)

@router.get("/repositories/{repository_id}/timeline")
def timeline(repository_id: int, start: datetime | None = None, end: datetime | None = None,
             limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    job = latest_job(db, repository_id)
    where = [Commit.repository_id == repository_id]
    if start:
        where.append(Commit.committed_at >= start)
    if end:
        where.append(Commit.committed_at <= end)
    months, people = {}, {}
    for when, person, cid, kind in db.execute(select(Commit.committed_at, Commit.contributor_id, Commit.id, CommitFile.change_type)
                                              .outerjoin(CommitFile).where(*where)):
        key = when.strftime("%Y-%m")
        m = months.setdefault(key, Counter())
        m[kind or "?"] += 1
        people.setdefault(key, {}).setdefault(person, set()).add(cid)
    commits = db.execute(select(Commit.sha, Commit.message, Commit.committed_at, Contributor.name.label("author"))
                         .join(Contributor).where(*where).order_by(Commit.committed_at.desc()).limit(limit).offset(offset))
    return {"months": [{"month": k, "commits": len(set().union(*people[k].values())), "contributors": len(people[k]),
                        "added": v["A"], "modified": v["M"], "deleted": v["D"]} for k, v in sorted(months.items())],
            "commits": [dict(r._mapping) for r in commits],
            "snapshots": [{"at": s.snapshot_at, **s.metrics} for s in
                          db.scalars(select(Snap).where(Snap.job_id == job).order_by(Snap.snapshot_at))
                          if (not start or s.snapshot_at.date() >= start.date()) and (not end or s.snapshot_at.date() <= end.date())]}

@router.get("/repositories/{repository_id}/commits/{sha}")
def commit_detail(repository_id: int, sha: str, db: Session = Depends(get_db)):
    c = db.scalar(select(Commit).filter_by(repository_id=repository_id, sha=sha))
    if not c:
        raise HTTPException(404, "Commit not found")
    files = db.scalars(select(CommitFile).where(CommitFile.commit_id == c.id))
    return {"sha": c.sha, "message": c.message, "committed_at": c.committed_at,
            "files": [{"path": f.path, "change": f.change_type, "additions": f.additions, "deletions": f.deletions} for f in files]}

@router.get("/repositories/{repository_id}/insights")
def insights(repository_id: int, db: Session = Depends(get_db)):
    rows = db.scalars(select(Insight).where(Insight.job_id == latest_job(db, repository_id)).order_by(Insight.id))
    return [{"rule": i.rule, "severity": i.severity, "message": i.message, "evidence": i.evidence} for i in rows]
