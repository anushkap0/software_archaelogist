from sqlalchemy import func, select
from datetime import timedelta
from app.models import (CochangeRelationship, Commit, CommitFile, ContributorFileActivity, Dependency, File,
                        FileMetric, TechnicalDebtMetric)
from app.services import cochange_service, contributor_service, dependency_service, importance_service, technical_debt_service

def compute_metrics(db, job, imports, structures):
    ids = {f.path: f.id for f in db.scalars(select(File).filter_by(job_id=job.id))}
    g = dependency_service.build_graph({p: imports[p] for p in imports if p in ids})
    g.add_nodes_from(ids)
    history = {path: (changes, authors) for path, changes, authors in db.execute(
        select(CommitFile.path, func.count(), func.count(func.distinct(Commit.contributor_id)))
        .join(Commit, Commit.id == CommitFile.commit_id)
        .where(Commit.repository_id == job.repository_id).group_by(CommitFile.path))}
    metrics = dependency_service.graph_metrics(g)
    for path, m in metrics.items():
        m["change_count"], m["author_count"] = history.get(path, (0, 0))
    scores = importance_service.score(metrics)
    db.add_all(Dependency(source_file_id=ids[a], target_file_id=ids[b]) for a, b in g.edges)
    columns = ("in_degree", "out_degree", "change_count", "author_count", "pagerank", "betweenness")
    db.add_all(FileMetric(file_id=ids[p], importance=scores[p]["importance"],
                          explanation={**scores[p], "degree_centrality": m["degree_centrality"]},
                          **{k: m[k] for k in columns}) for p, m in metrics.items())

    history = db.execute(select(CommitFile.path, Commit.contributor_id, Commit.id, Commit.committed_at,
                                CommitFile.additions, CommitFile.deletions)
                         .join(Commit, Commit.id == CommitFile.commit_id)
                         .where(Commit.repository_id == job.repository_id)).all()
    commits = {}
    for path, _, commit_id, *_ in history:
        commits.setdefault(commit_id, set()).add(path)
    db.add_all(CochangeRelationship(file_a_id=ids[a], file_b_id=ids[b], shared_commits=n, score=s)
               for a, b, n, s in cochange_service.cochange(list(commits.values())) if a in ids and b in ids)
    db.add_all(ContributorFileActivity(file_id=ids[p], contributor_id=c, **a)
               for (p, c), a in contributor_service.file_activity(history).items() if p in ids)
    newest = max((r[3] for r in history), default=None)
    recent = {}
    for r in history:
        if newest - r[3] <= timedelta(days=90):
            recent[r[0]] = recent.get(r[0], 0) + 1
    cyclic = {p for c in dependency_service.cycles(g) for p in c}
    lines = dict(db.execute(select(File.path, File.lines).where(File.job_id == job.id)).all())
    measured = {p: dict(change_count=metrics[p]["change_count"], recent_changes=recent.get(p, 0),
                        centrality=metrics[p]["pagerank"], coupling=g.in_degree(p) + g.out_degree(p),
                        complexity=s["complexity"], lines=lines[p], long_functions=s["long_functions"],
                        in_cycle=int(p in cyclic)) for p, s in structures.items() if p in ids}
    db.add_all(TechnicalDebtMetric(file_id=ids[p], **d) for p, d in technical_debt_service.score(measured).items())
