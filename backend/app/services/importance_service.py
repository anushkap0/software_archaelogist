import math

WEIGHTS = {"in_degree": .20, "out_degree": .05, "change_count": .20, "author_count": .10,
           "dependents": .20, "pagerank": .15, "betweenness": .10}

def score(metrics: dict[str, dict]) -> dict[str, dict]:
    """score = 100 * sum(weight * value / repo_max); change and author counts are log-scaled."""
    logged = {"change_count", "author_count"}
    val = lambda m, k: math.log1p(m[k]) if k in logged else m[k]
    top = {k: max((val(m, k) for m in metrics.values()), default=0) for k in WEIGHTS}
    out = {}
    for path, m in metrics.items():
        parts = {k: {"raw": m[k], "weight": w, "points": round(100 * w * val(m, k) / top[k], 2) if top[k] else 0}
                 for k, w in WEIGHTS.items()}
        out[path] = {"importance": round(min(100, sum(p["points"] for p in parts.values())), 2), "factors": parts}
    return out
