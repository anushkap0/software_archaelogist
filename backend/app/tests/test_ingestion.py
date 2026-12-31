import subprocess, shutil
import httpx, pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from app.core.database import Base
from app.models import AnalysisJob, Commit, File, Repository
from app.services import github_service, repository_service
from app.tasks import worker

@pytest.fixture
def git_repo(tmp_path):
    root = tmp_path / "r"
    (root / "node_modules").mkdir(parents=True)
    (root / "app.py").write_text("x = 1\n")
    (root / "node_modules" / "j.js").write_text("1")
    (root / "img.bin").write_bytes(b"\0\1")
    git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "user.name=T", "-c", "user.email=t@x.io", *a], check=True)
    git("init", "-q"); git("add", "app.py"); git("commit", "-qm", "one")
    return root

def test_scan_excludes(git_repo):
    assert [f["path"] for f in repository_service.scan(git_repo)] == ["app.py"]

def test_job_twice_no_duplicate_commits(git_repo, monkeypatch):
    meta = dict(description=None, stargazers_count=1, forks_count=0, language_bytes={}, created_at=None, updated_at=None)
    monkeypatch.setattr(github_service, "fetch_repository", lambda *a: meta)
    monkeypatch.setattr(repository_service, "clone", lambda o, n, dest: shutil.copytree(git_repo, dest))
    engine = create_engine("sqlite://"); Base.metadata.create_all(engine)
    with Session(engine) as db:
        repo = Repository(owner="a", name="b", url="u"); db.add(repo); db.commit()
        for _ in range(2):
            job = AnalysisJob(repository_id=repo.id); db.add(job); db.commit()
            worker.run_job(db, job)
            assert job.status == "completed", job.error
        assert len(db.scalars(select(Commit)).all()) == 1
        assert len(db.scalars(select(File)).all()) == 2

def test_retry_then_success():
    codes = iter([500, 200])
    client = httpx.Client(base_url="https://x", transport=httpx.MockTransport(lambda r: httpx.Response(next(codes), json={"ok": 1})))
    assert github_service._get(client, "/a", sleep=lambda s: None) == {"ok": 1}

def test_metrics_and_endpoints(git_repo, monkeypatch):
    from app.api.routes.files import dependencies, file_detail, files
    meta = dict(description=None, stargazers_count=0, forks_count=0, language_bytes={}, created_at=None, updated_at=None)
    monkeypatch.setattr(github_service, "fetch_repository", lambda *a: meta)
    monkeypatch.setattr(repository_service, "clone", lambda o, n, dest: shutil.copytree(git_repo, dest))
    engine = create_engine("sqlite://"); Base.metadata.create_all(engine)
    with Session(engine) as db:
        repo = Repository(owner="a", name="b", url="u"); db.add(repo); db.commit()
        job = AnalysisJob(repository_id=repo.id); db.add(job); db.commit()
        worker.run_job(db, job)
        assert job.status == "completed", job.error
        page = files(repo.id, search="", limit=10, offset=0, db=db)
        assert page["items"][0]["change_count"] == 1
        assert file_detail(page["items"][0]["id"], db=db)["explanation"]["factors"]
        from app.api.routes.intelligence import cochange, contributors, debt
        assert cochange(repo.id, limit=10, db=db) == {"pairs": []}
        assert debt(repo.id, limit=10, offset=0, db=db)["items"][0]["path"] == "app.py"
        assert contributors(repo.id, db=db)["leaderboard"][0]["name"] == "T"
        assert len(dependencies(repo.id, language=None, limit=10, db=db)["nodes"]) == 1
