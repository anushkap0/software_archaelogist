from sqlalchemy import JSON, Column, DateTime, Float, ForeignKey, Index, Integer, String, Table, Text, UniqueConstraint, func, text
from app.core.database import Base

ACTIVE = ("pending", "cloning", "parsing", "analyzing", "computing_metrics")

def pk(): return Column("id", Integer, primary_key=True)
def fk(name, target, **kw): return Column(name, ForeignKey(target, ondelete="CASCADE"), nullable=False, index=True, **kw)
def s(name, n=255, **kw): return Column(name, String(n), **kw)
def i(name): return Column(name, Integer, nullable=False, server_default="0")
def f(name): return Column(name, Float, nullable=False, server_default="0")
def ts(name): return Column(name, DateTime(timezone=True))
def table(name, *cols):
    return Table(name, Base.metadata, pk(), *cols,
                 Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()))
def model(t): return type(t.name.title().replace("_", ""), (Base,), {"__table__": t})

# Repository-wide history is stored once; analysis results are scoped to a job (run).
Repository = model(table("repositories",
    s("owner", nullable=False), s("name", nullable=False), s("url", 500, nullable=False),
    Column("description", Text), i("stars"), i("forks"), Column("languages", JSON),
    ts("repo_created_at"), ts("repo_updated_at"),
    UniqueConstraint("owner", "name")))
_active = text("status IN (%s)" % ",".join(f"'{x}'" for x in ACTIVE))
AnalysisJob = model(table("analysis_jobs",
    fk("repository_id", "repositories.id"), s("status", 30, nullable=False, server_default="pending"),
    i("progress"), Column("error", Text), ts("started_at"), ts("finished_at"),
    Index("uq_one_active_job", "repository_id", unique=True, postgresql_where=_active, sqlite_where=_active)))
Contributor = model(table("contributors",
    fk("repository_id", "repositories.id"), s("email", 320, nullable=False), s("name"),
    UniqueConstraint("repository_id", "email")))
Commit = model(table("commits",
    fk("repository_id", "repositories.id"), fk("contributor_id", "contributors.id"),
    s("sha", 40, nullable=False), Column("message", Text), ts("committed_at"),
    UniqueConstraint("repository_id", "sha"), Index("ix_commit_time", "repository_id", "committed_at")))
CommitFile = model(table("commit_files",
    fk("commit_id", "commits.id"), s("path", 1000, nullable=False), s("change_type", 1),
    i("additions"), i("deletions"), UniqueConstraint("commit_id", "path")))
File = model(table("files",
    fk("job_id", "analysis_jobs.id"), s("path", 1000, nullable=False), s("language", 40),
    s("kind", 20), i("size_bytes"), i("lines"), UniqueConstraint("job_id", "path")))
FileMetric = model(table("file_metrics",
    fk("file_id", "files.id"), i("in_degree"), i("out_degree"), i("change_count"), i("author_count"),
    f("pagerank"), f("betweenness"), f("importance"), Column("explanation", JSON), UniqueConstraint("file_id")))
Dependency = model(table("dependencies",
    fk("source_file_id", "files.id"), fk("target_file_id", "files.id"),
    UniqueConstraint("source_file_id", "target_file_id")))
CochangeRelationship = model(table("cochange_relationships",
    fk("file_a_id", "files.id"), fk("file_b_id", "files.id"), i("shared_commits"), f("score"),
    UniqueConstraint("file_a_id", "file_b_id")))
TechnicalDebtMetric = model(table("technical_debt_metrics",
    fk("file_id", "files.id"), f("score"), s("risk", 10), Column("factors", JSON),
    UniqueConstraint("file_id")))
ContributorFileActivity = model(table("contributor_file_activity",
    fk("file_id", "files.id"), fk("contributor_id", "contributors.id"), i("changes"),
    ts("last_changed_at"), f("expertise"), UniqueConstraint("file_id", "contributor_id")))
RepositorySnapshot = model(table("repository_snapshots",
    fk("job_id", "analysis_jobs.id"), ts("snapshot_at"), Column("metrics", JSON),
    UniqueConstraint("job_id", "snapshot_at")))
ArchitectureInsight = model(table("architecture_insights",
    fk("job_id", "analysis_jobs.id"), s("rule", 80), s("severity", 10), Column("message", Text),
    Column("evidence", JSON)))
