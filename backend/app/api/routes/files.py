import networkx as nx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import AnalysisJob, Dependency, File, FileMetric
from app.services.dependency_service import cycles

router = APIRouter(prefix="/api", tags=["files"])

def latest_job(db, repository_id):
    job = db.scalar(select(func.max(AnalysisJob.id)).where(
        AnalysisJob.repository_id == repository_id, AnalysisJob.status.in_(("ingested", "completed"))))
    if not job:
        raise HTTPException(409, "No successful analysis yet; check /status")
    return job

def view(f, m):
    return dict(id=f.id, path=f.path, language=f.language, kind=f.kind, lines=f.lines, size_bytes=f.size_bytes,
                importance=m.importance, change_count=m.change_count, author_count=m.author_count,
                in_degree=m.in_degree, out_degree=m.out_degree, pagerank=m.pagerank, betweenness=m.betweenness)

def rows(db, job):
    return select(File, FileMetric).join(FileMetric, FileMetric.file_id == File.id).where(File.job_id == job)

@router.get("/repositories/{repository_id}/importance")
@router.get("/repositories/{repository_id}/files")
def files(repository_id: int, search: str = "", limit: int = Query(50, ge=1, le=200),
          offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    q = rows(db, latest_job(db, repository_id))
    if search:
        q = q.where(File.path.icontains(search, autoescape=True))
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    page = db.execute(q.order_by(FileMetric.importance.desc(), File.path).limit(limit).offset(offset))
    return {"total": total, "items": [view(f, m) for f, m in page]}

@router.get("/repositories/{repository_id}/dependencies")
def dependencies(repository_id: int, language: str | None = None, limit: int = Query(300, ge=1, le=1000),
                 db: Session = Depends(get_db)):
    job = latest_job(db, repository_id)
    g = nx.DiGraph()
    g.add_nodes_from(db.scalars(select(File.id).where(File.job_id == job, File.language.is_not(None))))
    g.add_edges_from(db.execute(select(Dependency.source_file_id, Dependency.target_file_id)
                                .join(File, File.id == Dependency.source_file_id).where(File.job_id == job)).all())
    q = rows(db, job).where(File.language.is_not(None))
    if language:
        q = q.where(File.language == language)
    nodes = [view(f, m) for f, m in db.execute(q.order_by(FileMetric.importance.desc()).limit(limit))]
    shown = {n["id"] for n in nodes}
    return {"nodes": nodes, "edges": [{"source": a, "target": b} for a, b in g.edges if a in shown and b in shown],
            "cycles": cycles(g), "isolated": list(nx.isolates(g)), "truncated": len(nodes) == limit}

@router.get("/files/{file_id}")
def file_detail(file_id: int, db: Session = Depends(get_db)):
    row = db.execute(select(File, FileMetric).join(FileMetric).where(File.id == file_id)).first()
    if not row:
        raise HTTPException(404, "File not found")
    linked = lambda mine, other: [{"id": i, "path": p} for i, p in db.execute(
        select(File.id, File.path).join(Dependency, other == File.id).where(mine == file_id))]
    return {**view(*row), "explanation": row[1].explanation,
            "depends_on": linked(Dependency.source_file_id, Dependency.target_file_id),
            "used_by": linked(Dependency.target_file_id, Dependency.source_file_id)}
