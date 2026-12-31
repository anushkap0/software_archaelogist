from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.routes.files import latest_job
from app.core.database import get_db
from app.models import AnalysisJob, Commit, CommitFile, Dependency, File
from app.services.impact_service import Model, evaluate, top

router = APIRouter(prefix="/api", tags=["impact"])

def load(db, job_id):
    repo_id = db.get(AnalysisJob, job_id).repository_id
    ids = dict(db.execute(select(File.path, File.id).where(File.job_id == job_id)).all())
    path = {i: p for p, i in ids.items()}
    edges = [(path[a], path[b]) for a, b in db.execute(select(Dependency.source_file_id, Dependency.target_file_id)
             .where(Dependency.source_file_id.in_(select(File.id).where(File.job_id == job_id))))]
    commits = {}
    for cid, p in db.execute(select(Commit.id, CommitFile.path).join(CommitFile, CommitFile.commit_id == Commit.id)
                             .where(Commit.repository_id == repo_id).order_by(Commit.committed_at, Commit.id)):
        commits.setdefault(cid, set()).add(p)
    return ids, edges, list(commits.values())

@router.get("/files/{file_id}/impact")
def impact(file_id: int, db: Session = Depends(get_db)):
    file = db.get(File, file_id)
    if not file:
        raise HTTPException(404, "File not found")
    ids, edges, commits = load(db, file.job_id)
    model = Model(commits, edges)
    scores = {f: s for f, s in model.combined(file.path).items() if f in ids}
    history, deps = model.history(file.path), model.dependency(file.path)
    return [{"id": ids[f], "path": f, "score": round(s, 3), "cochange_rate": round(history.get(f, 0), 3),
             "linked": deps.get(f, 0) == 1} for f, s in top(scores)]

@router.get("/repositories/{repository_id}/impact-evaluation")
def impact_evaluation(repository_id: int, db: Session = Depends(get_db)):
    ids, edges, commits = load(db, latest_job(db, repository_id))
    return evaluate(commits, edges, set(ids))
