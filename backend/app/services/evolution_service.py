import subprocess
from collections import Counter
from datetime import datetime
from app.services import dependency_service, repository_service, tree_sitter_service

SNAPSHOTS = 8

def measure(sources: dict[str, bytes], previous_edges: set):
    """Structural metrics for one historical tree. Returns (metrics, edges)."""
    code = {p: s for p, s in sources.items() if tree_sitter_service.parser_for(p)}
    g = dependency_service.build_graph({p: tree_sitter_service.extract_imports(p, s) for p, s in code.items()})
    shape = {p: tree_sitter_service.structure(p, s) for p, s in code.items()}
    edges, by_dir = set(g.edges), Counter()
    for p, v in shape.items():
        by_dir[p.rsplit("/", 1)[0] if "/" in p else "(root)"] += v["complexity"]
    return {"files": len(sources), "dependencies": len(edges),
            "files_in_cycles": sum(map(len, dependency_service.cycles(g))),
            "complexity": sum(by_dir.values()), "complexity_by_directory": dict(by_dir),
            "long_functions": sum(v["long_functions"] for v in shape.values()),
            "languages": dict(Counter(filter(None, (repository_service.classify(p)[1] for p in sources)))),
            "edges_added": len(edges - previous_edges), "edges_removed": len(previous_edges - edges)}, edges

def git_snapshots(root):
    """Check out evenly spaced first-parent commits (never runs hooks from the repository)."""
    git = lambda *a: subprocess.run(["git", "-C", str(root), "-c", "core.symlinks=false", *a], check=True,
                                    capture_output=True, text=True, timeout=300).stdout
    log = git("log", "--first-parent", "--reverse", "--format=%H %cI").split("\n")[:-1]
    picks = sorted({round(i * (len(log) - 1) / (SNAPSHOTS - 1)) for i in range(SNAPSHOTS)})
    out, edges = [], set()
    for i in picks:
        sha, when = log[i].split(" ")
        git("checkout", "--quiet", "--force", sha)
        sources = {f["path"]: (root / f["path"]).read_bytes() for f in repository_service.scan(root)}
        metrics, edges = measure(sources, edges)
        out.append((datetime.fromisoformat(when.replace("Z", "+00:00")), {**metrics, "sha": sha}))
    return out
