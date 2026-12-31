import posixpath
import networkx as nx

JS_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs")

def resolve(path: str, spec: str, files: set[str]) -> str | None:
    """Map an import to a repository file, or None (external or ambiguous)."""
    folder = posixpath.dirname(path)
    first = lambda cands: next((c for c in map(posixpath.normpath, cands) if c in files and c != path), None)
    def suffix(tail):
        hits = [f for f in files if f == tail or f.endswith("/" + tail)]
        return hits[0] if len(hits) == 1 and hits[0] != path else None
    if path.endswith(".py"):
        module, _, name = spec.partition(":")
        dots = len(module) - len(module.lstrip("."))
        rel = module[dots:].replace(".", "/")
        if dots:
            base = folder
            for _ in range(dots - 1):
                base = posixpath.dirname(base)
            bases = [base]
        else:
            parts = folder.split("/") if folder else []
            bases = ["", "src"] + ["/".join(parts[:i]) for i in range(len(parts), 0, -1)]
        targets = ([posixpath.join(rel, name)] if name and name != "*" else []) + [rel]
        return first(posixpath.join(b, t + end) if t else posixpath.join(b, "__init__.py")
                     for t in targets for b in bases for end in (".py", "/__init__.py"))
    if path.endswith(JS_EXT):
        if not spec.startswith("."):
            return None
        base = posixpath.join(folder, spec)
        stem = base.rsplit(".", 1)[0] if base.endswith((".js", ".jsx")) else base
        return first([base] + [stem + e for e in JS_EXT] + [f"{base}/index{e}" for e in JS_EXT])
    if path.endswith(".java"):
        static = spec.startswith("static ")
        parts = spec.removeprefix("static ").split(".")
        if parts[-1] == "*":
            return None
        return suffix("/".join(parts[:-1] if static else parts) + ".java")
    return first([posixpath.join(folder, spec)]) or suffix(spec)

def build_graph(imports: dict[str, list[str]]) -> nx.DiGraph:
    files = set(imports)
    g = nx.DiGraph()
    g.add_nodes_from(sorted(files))
    for path, specs in imports.items():
        g.add_edges_from((path, t) for s in specs if (t := resolve(path, s, files)))
    return g

def graph_metrics(g: nx.DiGraph):
    if not g:
        return {}
    pr = nx.pagerank(g)
    bt = nx.betweenness_centrality(g, k=min(len(g), 500), seed=1)  # sampled on large graphs
    degree = nx.degree_centrality(g) if len(g) > 1 else {n: 0 for n in g}
    small = len(g) <= 3000
    return {n: dict(in_degree=g.in_degree(n), out_degree=g.out_degree(n), pagerank=pr[n], betweenness=bt[n],
                    degree_centrality=degree[n],
                    dependents=len(nx.ancestors(g, n)) if small else g.in_degree(n)) for n in g}

def cycles(g):
    return [sorted(c) for c in nx.strongly_connected_components(g) if len(c) > 1]
