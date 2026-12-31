from sqlalchemy import select
from app.models import (ArchitectureInsight, CochangeRelationship as Pair, ContributorFileActivity as Activity,
                        Dependency, File, FileMetric, RepositorySnapshot)
from app.services.contributor_service import summarize
from app.services.dependency_service import cycles
import networkx as nx

def generate(db, job):
    """Rule-based insights; every one carries the numbers that triggered it."""
    out = []
    add = lambda rule, sev, msg, **ev: out.append(ArchitectureInsight(job_id=job.id, rule=rule, severity=sev, message=msg, evidence=ev))
    rows = db.execute(select(File.id, File.path, FileMetric.in_degree, FileMetric.change_count, FileMetric.pagerank)
                      .join(FileMetric, FileMetric.file_id == File.id).where(File.job_id == job.id)).all()
    path = {r.id: r.path for r in rows}
    ranked = sorted((r.change_count for r in rows), reverse=True)
    hot = max(3, ranked[len(ranked) // 10] if ranked else 3)  # top 10% of change counts, at least 3
    for r in sorted(rows, key=lambda r: -r.pagerank):
        if r.change_count >= hot and r.in_degree >= 3:
            add("central_hotspot", "high", f"{r.path} is changed often and {r.in_degree} files depend on it",
                changes=r.change_count, dependents=r.in_degree)
    g = nx.DiGraph((path[a], path[b]) for a, b in db.execute(select(Dependency.source_file_id, Dependency.target_file_id)
                   .where(Dependency.source_file_id.in_(path))).all())
    for c in cycles(g):
        add("circular_dependency", "medium", f"{len(c)} files form a circular dependency", files=c[:20])
    for p in db.scalars(select(Pair).where(Pair.file_a_id.in_(path), Pair.score >= .6, Pair.shared_commits >= 5)
                        .order_by(Pair.score.desc()).limit(10)):
        add("strong_cochange", "medium", f"{path[p.file_a_id]} and {path[p.file_b_id]} usually change together",
            score=p.score, shared_commits=p.shared_commits)
    acts = [(path[a.file_id], a.contributor_id, a.changes, a.last_changed_at, a.expertise)
            for a in db.scalars(select(Activity).where(Activity.file_id.in_(path)))]
    for m in summarize(acts, max((a[3] for a in acts), default=None))[1]:
        if m["single_recent_contributor"]:
            add("knowledge_concentration", "high", f"Only one contributor has substantial recent work in {m['module']}",
                module=m["module"])
    snaps = db.scalars(select(RepositorySnapshot).where(RepositorySnapshot.job_id == job.id)
                       .order_by(RepositorySnapshot.snapshot_at)).all()
    if len(snaps) > 1:
        old, new = (s.metrics["complexity_by_directory"] for s in (snaps[0], snaps[-1]))
        for d, v in new.items():
            if d in old and v >= old[d] + 10 and v >= old[d] * 1.5:
                add("growing_complexity", "medium", f"Branching complexity is rising in {d}", before=old[d], after=v)
    db.add_all(out)
