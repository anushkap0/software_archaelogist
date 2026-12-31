BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

CREATE TABLE repositories (
    id SERIAL NOT NULL, 
    owner VARCHAR(255) NOT NULL, 
    name VARCHAR(255) NOT NULL, 
    url VARCHAR(500) NOT NULL, 
    description TEXT, 
    stars INTEGER DEFAULT '0' NOT NULL, 
    forks INTEGER DEFAULT '0' NOT NULL, 
    languages JSON, 
    repo_created_at TIMESTAMP WITH TIME ZONE, 
    repo_updated_at TIMESTAMP WITH TIME ZONE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (owner, name)
);

CREATE TABLE analysis_jobs (
    id SERIAL NOT NULL, 
    repository_id INTEGER NOT NULL, 
    status VARCHAR(30) DEFAULT 'pending' NOT NULL, 
    progress INTEGER DEFAULT '0' NOT NULL, 
    error TEXT, 
    started_at TIMESTAMP WITH TIME ZONE, 
    finished_at TIMESTAMP WITH TIME ZONE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(repository_id) REFERENCES repositories (id) ON DELETE CASCADE
);

CREATE INDEX ix_analysis_jobs_repository_id ON analysis_jobs (repository_id);

CREATE UNIQUE INDEX uq_one_active_job ON analysis_jobs (repository_id) WHERE status IN ('pending','cloning','parsing','analyzing','computing_metrics');

CREATE TABLE contributors (
    id SERIAL NOT NULL, 
    repository_id INTEGER NOT NULL, 
    email VARCHAR(320) NOT NULL, 
    name VARCHAR(255), 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(repository_id) REFERENCES repositories (id) ON DELETE CASCADE, 
    UNIQUE (repository_id, email)
);

CREATE INDEX ix_contributors_repository_id ON contributors (repository_id);

CREATE TABLE architecture_insights (
    id SERIAL NOT NULL, 
    job_id INTEGER NOT NULL, 
    rule VARCHAR(80), 
    severity VARCHAR(10), 
    message TEXT, 
    evidence JSON, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(job_id) REFERENCES analysis_jobs (id) ON DELETE CASCADE
);

CREATE INDEX ix_architecture_insights_job_id ON architecture_insights (job_id);

CREATE TABLE commits (
    id SERIAL NOT NULL, 
    repository_id INTEGER NOT NULL, 
    contributor_id INTEGER NOT NULL, 
    sha VARCHAR(40) NOT NULL, 
    message TEXT, 
    committed_at TIMESTAMP WITH TIME ZONE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(contributor_id) REFERENCES contributors (id) ON DELETE CASCADE, 
    FOREIGN KEY(repository_id) REFERENCES repositories (id) ON DELETE CASCADE, 
    UNIQUE (repository_id, sha)
);

CREATE INDEX ix_commit_time ON commits (repository_id, committed_at);

CREATE INDEX ix_commits_contributor_id ON commits (contributor_id);

CREATE INDEX ix_commits_repository_id ON commits (repository_id);

CREATE TABLE files (
    id SERIAL NOT NULL, 
    job_id INTEGER NOT NULL, 
    path VARCHAR(1000) NOT NULL, 
    language VARCHAR(40), 
    kind VARCHAR(20), 
    size_bytes INTEGER DEFAULT '0' NOT NULL, 
    lines INTEGER DEFAULT '0' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(job_id) REFERENCES analysis_jobs (id) ON DELETE CASCADE, 
    UNIQUE (job_id, path)
);

CREATE INDEX ix_files_job_id ON files (job_id);

CREATE TABLE repository_snapshots (
    id SERIAL NOT NULL, 
    job_id INTEGER NOT NULL, 
    snapshot_at TIMESTAMP WITH TIME ZONE, 
    metrics JSON, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(job_id) REFERENCES analysis_jobs (id) ON DELETE CASCADE, 
    UNIQUE (job_id, snapshot_at)
);

CREATE INDEX ix_repository_snapshots_job_id ON repository_snapshots (job_id);

CREATE TABLE cochange_relationships (
    id SERIAL NOT NULL, 
    file_a_id INTEGER NOT NULL, 
    file_b_id INTEGER NOT NULL, 
    shared_commits INTEGER DEFAULT '0' NOT NULL, 
    score FLOAT DEFAULT '0' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(file_a_id) REFERENCES files (id) ON DELETE CASCADE, 
    FOREIGN KEY(file_b_id) REFERENCES files (id) ON DELETE CASCADE, 
    UNIQUE (file_a_id, file_b_id)
);

CREATE INDEX ix_cochange_relationships_file_a_id ON cochange_relationships (file_a_id);

CREATE INDEX ix_cochange_relationships_file_b_id ON cochange_relationships (file_b_id);

CREATE TABLE commit_files (
    id SERIAL NOT NULL, 
    commit_id INTEGER NOT NULL, 
    path VARCHAR(1000) NOT NULL, 
    change_type VARCHAR(1), 
    additions INTEGER DEFAULT '0' NOT NULL, 
    deletions INTEGER DEFAULT '0' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(commit_id) REFERENCES commits (id) ON DELETE CASCADE, 
    UNIQUE (commit_id, path)
);

CREATE INDEX ix_commit_files_commit_id ON commit_files (commit_id);

CREATE TABLE contributor_file_activity (
    id SERIAL NOT NULL, 
    file_id INTEGER NOT NULL, 
    contributor_id INTEGER NOT NULL, 
    changes INTEGER DEFAULT '0' NOT NULL, 
    last_changed_at TIMESTAMP WITH TIME ZONE, 
    expertise FLOAT DEFAULT '0' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(contributor_id) REFERENCES contributors (id) ON DELETE CASCADE, 
    FOREIGN KEY(file_id) REFERENCES files (id) ON DELETE CASCADE, 
    UNIQUE (file_id, contributor_id)
);

CREATE INDEX ix_contributor_file_activity_contributor_id ON contributor_file_activity (contributor_id);

CREATE INDEX ix_contributor_file_activity_file_id ON contributor_file_activity (file_id);

CREATE TABLE dependencies (
    id SERIAL NOT NULL, 
    source_file_id INTEGER NOT NULL, 
    target_file_id INTEGER NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(source_file_id) REFERENCES files (id) ON DELETE CASCADE, 
    FOREIGN KEY(target_file_id) REFERENCES files (id) ON DELETE CASCADE, 
    UNIQUE (source_file_id, target_file_id)
);

CREATE INDEX ix_dependencies_source_file_id ON dependencies (source_file_id);

CREATE INDEX ix_dependencies_target_file_id ON dependencies (target_file_id);

CREATE TABLE file_metrics (
    id SERIAL NOT NULL, 
    file_id INTEGER NOT NULL, 
    in_degree INTEGER DEFAULT '0' NOT NULL, 
    out_degree INTEGER DEFAULT '0' NOT NULL, 
    change_count INTEGER DEFAULT '0' NOT NULL, 
    author_count INTEGER DEFAULT '0' NOT NULL, 
    pagerank FLOAT DEFAULT '0' NOT NULL, 
    betweenness FLOAT DEFAULT '0' NOT NULL, 
    importance FLOAT DEFAULT '0' NOT NULL, 
    explanation JSON, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(file_id) REFERENCES files (id) ON DELETE CASCADE, 
    UNIQUE (file_id)
);

CREATE INDEX ix_file_metrics_file_id ON file_metrics (file_id);

CREATE TABLE technical_debt_metrics (
    id SERIAL NOT NULL, 
    file_id INTEGER NOT NULL, 
    score FLOAT DEFAULT '0' NOT NULL, 
    risk VARCHAR(10), 
    factors JSON, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT (CURRENT_TIMESTAMP) NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(file_id) REFERENCES files (id) ON DELETE CASCADE, 
    UNIQUE (file_id)
);

CREATE INDEX ix_technical_debt_metrics_file_id ON technical_debt_metrics (file_id);

INSERT INTO alembic_version (version_num) VALUES ('0001') RETURNING alembic_version.version_num;

COMMIT;

