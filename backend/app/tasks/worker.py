import logging, tempfile, time
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy import select, update
from app.core.database import SessionLocal
from app.services.parse_cache import ParseCache
from app.models import ACTIVE, AnalysisJob, Commit, CommitFile, Contributor, File, Repository, RepositorySnapshot
from app.services import analysis_service, evolution_service, insight_service, git_history_service, github_service, repository_service, tree_sitter_service

log = logging.getLogger("worker")
now = lambda: datetime.now(timezone.utc)
parse = lambda v: datetime.fromisoformat(v.replace("Z", "+00:00")) if v else None

def store_history(db, repo_id, history):
    people = {c.email: c.id for c in db.scalars(select(Contributor).filter_by(repository_id=repo_id))}
    known = set(db.scalars(select(Commit.sha).where(Commit.repository_id == repo_id)))
    for c in history:
        if c["sha"] in known:
            continue
        if c["email"] not in people:
            person = Contributor(repository_id=repo_id, email=c["email"], name=c["name"])
            db.add(person)
            db.flush()
            people[c["email"]] = person.id
        row = Commit(repository_id=repo_id, contributor_id=people[c["email"]], sha=c["sha"],
                     message=c["message"], committed_at=c["committed_at"])
        db.add(row)
        db.flush()
        db.add_all(CommitFile(commit_id=row.id, path=p[:1000], **v) for p, v in c["files"].items())

def run_job(db, job):
    repo = db.get(Repository, job.repository_id)
    def stage(status, progress):
        job.status, job.progress = status, progress
        db.commit()
    try:
        job.started_at = now()
        stage("cloning", 5)
        meta = github_service.fetch_repository(repo.owner, repo.name)
        repo.description, repo.stars, repo.forks = meta["description"], meta["stargazers_count"], meta["forks_count"]
        repo.languages = meta["language_bytes"]
        repo.repo_created_at, repo.repo_updated_at = parse(meta["created_at"]), parse(meta["updated_at"])
        with tempfile.TemporaryDirectory(prefix="archaeo-") as tmp:  # removed even on failure
            root = Path(tmp, "repo")
            repository_service.clone(repo.owner, repo.name, root)
            stage("parsing", 40)
            files = repository_service.scan(root)
            cache = ParseCache(repo.id)
            parsed = {f["path"]: cache.parse(f["path"], (root / f["path"]).read_bytes())
                      for f in files if tree_sitter_service.parser_for(f["path"])}
            cache.save()
            imports = {p: v[0] for p, v in parsed.items()}
            structures = {p: v[1] for p, v in parsed.items()}
            log.info("parsed %s files, %s from cache", len(parsed), cache.hits)
            stage("analyzing", 60)
            history = git_history_service.read_history(root)
            snapshots = evolution_service.git_snapshots(root)
        stage("computing_metrics", 75)
        db.add_all(File(job_id=job.id, **f) for f in files)
        store_history(db, repo.id, history)
        db.flush()
        analysis_service.compute_metrics(db, job, imports, structures)
        db.add_all(RepositorySnapshot(job_id=job.id, snapshot_at=at, metrics=m)
                   for at, m in {at: m for at, m in snapshots}.items())
        db.flush()
        insight_service.generate(db, job)
        job.finished_at = now()
        stage("completed", 100)
    except Exception as exc:
        log.exception("job %s failed", job.id)
        db.rollback()
        safe = isinstance(exc, (github_service.GitHubError, ValueError))
        job.status, job.finished_at = "failed", now()
        job.error = str(exc) if safe else f"Analysis failed ({type(exc).__name__}); see worker logs"
        db.commit()

def main():
    logging.basicConfig(level="INFO")
    with SessionLocal() as db:  # single worker: anything mid-run was interrupted
        db.execute(update(AnalysisJob).where(AnalysisJob.status.in_(ACTIVE[1:]))
                   .values(status="failed", error="Worker restarted during analysis"))
        db.commit()
    while True:
        with SessionLocal() as db:
            job = db.scalar(select(AnalysisJob).filter_by(status="pending").order_by(AnalysisJob.id)
                            .limit(1).with_for_update(skip_locked=True))
            if job:
                run_job(db, job)
                continue
        time.sleep(3)

if __name__ == "__main__":
    main()
