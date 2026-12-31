"""Bug hotspot ranking: logistic regression on history; 'fix' commits are identified by message."""
import re
from datetime import timedelta
import numpy as np

FIX = re.compile(r"\b(fix(es|ed)?|bug|defect|hotfix|regression)\b", re.I)
# commit = (committed_at, author_id, message, set_of_paths), oldest first

def features(past, files):
    recent_from = past[-1][0] - timedelta(days=180) if past else None
    stats = {f: [0, set(), 0, 0] for f in files}
    for when, author, message, paths in past:
        for f in paths & files:
            s = stats[f]
            s[0] += 1
            s[1].add(author)
            s[2] += bool(FIX.search(message or ""))
            s[3] += when >= recent_from
    return np.log1p([[stats[f][0], len(stats[f][1]), stats[f][2], stats[f][3]] for f in sorted(files)])

def fit(x, y, steps=2000, rate=0.1):
    mean, std = x.mean(0), x.std(0) + 1e-9
    a = np.c_[np.ones(len(x)), (x - mean) / std]
    w = np.zeros(a.shape[1])
    for _ in range(steps):
        w -= rate * (a.T @ (1 / (1 + np.exp(-a @ w)) - y) / len(y) + 0.01 * np.r_[0, w[1:]])
    return lambda z: 1 / (1 + np.exp(-np.c_[np.ones(len(z)), (z - mean) / std] @ w))

def analyse(commits, files, k=10):
    names, n = sorted(files), len(commits)
    label = lambda part: np.array([any(f in p and FIX.search(m or "") for _, _, m, p in part) for f in names], float)
    a, b = int(n * .6), int(n * .8)
    if n < 50 or len(names) < k or not 0 < label(commits[a:b]).sum() < len(names):
        return {"available": False, "reason": "Not enough history or fix commits", "files": []}
    model = fit(features(commits[:a], files), label(commits[a:b]))
    test_x, truth = features(commits[:b], files), label(commits[b:])
    precision = lambda scores: round(float(truth[np.argsort(-scores, kind="stable")[:k]].mean()), 3)
    final = fit(features(commits[:b], files), truth)  # newest labelled window for live ranking
    risk = final(features(commits, files))
    return {"available": True, "k": k,
            "evaluation": {"model": precision(model(test_x)), "most_changed": precision(test_x[:, 0]),
                           "most_past_fixes": precision(test_x[:, 2]), "share_of_all_files": round(float(truth.mean()), 3)},
            "files": [{"path": names[i], "risk": round(float(risk[i]), 3)} for i in np.argsort(-risk, kind="stable")[:20]]}
