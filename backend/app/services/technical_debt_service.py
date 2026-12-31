import math
from app.core.config import limits

WEIGHTS = {"change_count": .18, "recent_changes": .12, "centrality": .10, "coupling": .15,
           "complexity": .20, "lines": .10, "long_functions": .10, "in_cycle": .05}

def risk(score):
    return "critical" if score >= 75 else "high" if score >= 50 else "moderate" if score >= 25 else "low"

def score(measured: dict[str, dict], weights=None) -> dict[str, dict]:
    """Heuristic ranking: each measured value is log-scaled against the repository maximum."""
    weights = weights or limits.debt_weights or WEIGHTS
    top = {k: max((m[k] for m in measured.values()), default=0) for k in weights}
    total = sum(weights.values()) or 1
    out = {}
    for path, m in measured.items():
        factors = {}
        for k, w in weights.items():
            if k == "centrality":
                norm = m[k] / top[k] if top[k] else 0
            else:
                norm = math.log1p(m[k]) / math.log1p(top[k]) if top[k] else 0
            factors[k] = {"measured": m[k], "points": round(100 * w * norm / total, 2)}
        value = round(min(100, sum(f["points"] for f in factors.values())), 2)
        out[path] = {"score": value, "risk": risk(value), "factors": factors}
    return out
