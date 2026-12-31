import networkx as nx
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.routes.files import latest_job
from app.api.routes.impact import load
from app.core.database import get_db
from app.models import Commit, CommitFile, Contributor, ContributorFileActivity as Activity, File, FileMetric, TechnicalDebtMetric as Debt
from app.services import bug_service
from app.services.impact_service import Model, top

router = APIRouter(prefix="/api/repositories/{repository_id}", tags=["predictions"])

@router.get("/bug-hotspots")
def bug_hotspots(repository_id: int, db: Session = Depends(get_db)):
    files = set(db.scalars(select(File.path).where(File.job_id == latest_job(db, repository_id), File.kind == "source")))
    commits = {}
    for cid, when, who, msg, path in db.execute(
            select(Commit.id, Commit.committed_at, Commit.contributor_id, Commit.message, CommitFile.path)
            .join(CommitFile, CommitFile.commit_id == Commit.id).where(Commit.repository_id == repository_id)
            .order_by(Commit.committed_at, Commit.id)):
        commits.setdefault(cid, (when, who, msg, set()))[3].add(path)
    return bug_service.analyse(list(commits.values()), files)

@router.get("/onboarding")
def onboarding(repository_id: int, db: Session = Depends(get_db)):
    """The 10 most important source files, ordered so that imported files come first."""
    job = latest_job(db, repository_id)
    ids, edges, _ = load(db, job)
    best = db.scalars(select(File.path).join(FileMetric).where(File.job_id == job, File.kind == "source")
                      .order_by(FileMetric.importance.desc(), File.path).limit(10)).all()
    g = nx.DiGraph(edges)
    g.add_nodes_from(best)
    dag = nx.condensation(g)  # collapses cycles
    order = [p for n in reversed(list(nx.topological_sort(dag))) for p in sorted(dag.nodes[n]["members"]) if p in best]
    return [{"id": ids[p], "path": p, "uses": [q for q in g.successors(p) if q in best]} for p in order]

class PullRequest(BaseModel):
    files: list[str] = Field(min_length=1, max_length=300)

@router.post("/pr-risk")
def pr_risk(repository_id: int, body: PullRequest, db: Session = Depends(get_db)):
    job = latest_job(db, repository_id)
    ids, edges, commits = load(db, job)
    known = [f for f in body.files if f in ids]
    debt = dict(db.execute(select(File.path, Debt.score).join(Debt).where(File.job_id == job, File.path.in_(known))).all())
    model, missing = Model(commits, edges), {}
    for f in known:
        for other, rate in top(model.history(f)):
            if other in ids and other not in body.files and rate >= 0.3:
                missing[other] = max(rate, missing.get(other, 0))
    reviewers = {}
    for name, exp in db.execute(select(Contributor.name, Activity.expertise).join(Activity, Activity.contributor_id == Contributor.id)
                                .where(Activity.file_id.in_([ids[f] for f in known]))):
        reviewers[name] = reviewers.get(name, 0) + exp
    worst = max(debt.values(), default=0)
    return {"level": "high" if worst >= 50 else "moderate" if worst >= 25 else "low",
            "files": [{"path": f, "debt": debt.get(f)} for f in known],
            "unknown_files": [f for f in body.files if f not in ids],
            "possibly_missing": [p for p, _ in top(missing)],
            "suggested_reviewers": [n for n, _ in top(reviewers, 3)]}
