"""SYNTHETIC data, run through the same algorithms as a real repository."""
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from app.models import AnalysisJob, File, Repository, RepositorySnapshot
from app.services import analysis_service, evolution_service, insight_service, repository_service, tree_sitter_service
from app.tasks.worker import store_history

SOURCES = {
    "shop/core/db.py": "def connect(url):\n    if url and url.startswith('x'):\n        return url\n    return None\n",
    "shop/core/config.py": "from shop.core import db\nDEBUG = False\n",
    "shop/users/models.py": "from shop.core import db\n",
    "shop/users/service.py": "from shop.users import models\nfrom shop.core import db, config\n",
    "shop/orders/models.py": "from shop.core import db\nfrom shop.users import models\n",
    "shop/orders/service.py": "from shop.orders import models\nfrom shop.payments import gateway\nfrom shop.core import db\n\ndef total(items):\n    s = 0\n    for i in items:\n        if i > 0 and i < 1000:\n            s += i\n    return s\n",
    "shop/payments/gateway.py": "from shop.orders import service\nfrom shop.core import config\n",
    "shop/api/routes.py": "from shop.orders import service\nfrom shop.users import service as users\n",
    "tests/test_orders.py": "from shop.orders import service\n",
    "README.md": "# Synthetic shop\n",
}
PEOPLE = ["Asha (synthetic)", "Ben (synthetic)", "Chen (synthetic)"]

def history():
    paths, start, out = list(SOURCES), datetime(2025, 1, 6, tzinfo=timezone.utc), []
    for n in range(60):
        if n < len(paths):
            touched, who = [paths[n]], n % 3
        elif n % 3 == 0:
            touched, who = ["shop/orders/service.py", "shop/payments/gateway.py"], 1
        elif n % 3 == 1:
            touched, who = ["shop/core/db.py"], n % 2
        else:
            touched, who = [paths[n % len(paths)], "tests/test_orders.py"], 2 if n < 30 else 0
        out.append(dict(sha=f"{n:040x}", email=f"dev{who}@example.invalid", name=PEOPLE[who],
                        message=f"synthetic change {n}", committed_at=start + timedelta(days=n * 9),
                        files={p: dict(change_type="A" if n < len(paths) else "M", additions=8, deletions=2) for p in touched}))
    return out

def load(db):
    if repo := db.scalar(select(Repository).filter_by(owner="synthetic_demo")):
        return repo
    repo = Repository(owner="synthetic_demo", name="shop", url="synthetic://demo", stars=0, forks=0,
                      description="SYNTHETIC DEMO DATA - not a real repository", languages={"Python": 1})
    db.add(repo)
    db.flush()
    job = AnalysisJob(repository_id=repo.id, status="completed", progress=100)
    db.add(job)
    db.flush()
    sources = {p: s.encode() for p, s in SOURCES.items()}
    for p, s in sources.items():
        kind, lang = repository_service.classify(p)
        db.add(File(job_id=job.id, path=p, kind=kind, language=lang, size_bytes=len(s), lines=len(s.splitlines())))
    commits = history()
    store_history(db, repo.id, commits)
    db.flush()
    code = {p: s for p, s in sources.items() if p.endswith(".py")}
    analysis_service.compute_metrics(db, job,
        {p: tree_sitter_service.extract_imports(p, s) for p, s in code.items()},
        {p: tree_sitter_service.structure(p, s) for p, s in code.items()})
    edges = set()
    for n in (2, 5, 7, len(sources)):  # files appear in the order they were added
        metrics, edges = evolution_service.measure(dict(list(sources.items())[:n]), edges)
        db.add(RepositorySnapshot(job_id=job.id, snapshot_at=commits[n - 1]["committed_at"], metrics=metrics))
    db.flush()
    insight_service.generate(db, job)
    db.commit()
    return repo
