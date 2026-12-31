from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import ACTIVE, AnalysisJob, Commit, Contributor, Dependency, File, Repository
from app.schemas.repository import AnalyzeRequest, JobOut, RepositoryOut
from app.services.github_url import parse_github_url

router = APIRouter(prefix="/api/repositories", tags=["repositories"])

def _get_or_create_repo(db: Session, owner: str, name: str):
    query = select(Repository).filter_by(owner=owner, name=name)
    if repo := db.scalar(query):
        return repo
    try:
        repo = Repository(owner=owner, name=name, url=f"https://github.com/{owner}/{name}")
        db.add(repo)
        db.commit()
        return repo
    except IntegrityError:  # concurrent insert
        db.rollback()
        return db.scalar(query)

@router.post("/analyze", response_model=JobOut, status_code=202)
def analyze(body: AnalyzeRequest, db: Session = Depends(get_db)):
    try:
        owner, name = parse_github_url(body.url)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    repo = _get_or_create_repo(db, owner, name)
    active = select(AnalysisJob).where(AnalysisJob.repository_id == repo.id, AnalysisJob.status.in_(ACTIVE))
    if job := db.scalar(active):
        return job
    try:
        job = AnalysisJob(repository_id=repo.id)
        db.add(job)
        db.commit()
    except IntegrityError:  # another request queued it first
        db.rollback()
        job = db.scalar(active)
    db.refresh(job)
    return job

@router.get("", response_model=list[RepositoryOut])
def list_repositories(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
                      db: Session = Depends(get_db)):
    return db.scalars(select(Repository).order_by(Repository.id.desc()).limit(limit).offset(offset)).all()

@router.get("/{repository_id}", response_model=RepositoryOut)
def get_repository(repository_id: int, db: Session = Depends(get_db)):
    if repo := db.get(Repository, repository_id):
        return repo
    raise HTTPException(404, "Repository not found")

@router.get("/{repository_id}/status", response_model=JobOut)
def get_status(repository_id: int, db: Session = Depends(get_db)):
    job = db.scalar(select(AnalysisJob).filter_by(repository_id=repository_id)
                    .order_by(AnalysisJob.id.desc()).limit(1))
    if not job:
        raise HTTPException(404, "No analysis found for this repository")
    return job

@router.get("/{repository_id}/overview")
def overview(repository_id: int, db: Session = Depends(get_db)):
    repo = get_repository(repository_id, db)
    job_id = db.scalar(select(func.max(AnalysisJob.id)).where(
        AnalysisJob.repository_id == repository_id, AnalysisJob.status.in_(("ingested", "completed"))))
    if not job_id:
        raise HTTPException(409, "No successful analysis yet; check /status")
    count = lambda m, *w: db.scalar(select(func.count()).select_from(m).where(*w))
    return {"repository": RepositoryOut.model_validate(repo), "job_id": job_id,
            "commits": count(Commit, Commit.repository_id == repository_id),
            "contributors": count(Contributor, Contributor.repository_id == repository_id),
            "files": count(File, File.job_id == job_id),
            "dependencies": count(Dependency, Dependency.source_file_id.in_(select(File.id).where(File.job_id == job_id))),
            "source_files": count(File, File.job_id == job_id, File.kind == "source")}
