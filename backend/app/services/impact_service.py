"""Change impact prediction: which other files are likely to change with a given file."""
from collections import Counter, defaultdict

BULK, W_HISTORY, W_DEPENDENCY = 30, 0.7, 0.3  # fixed in advance, not tuned on test commits

class Model:
    def __init__(self, commits, edges):
        self.count, self.together = Counter(), defaultdict(Counter)
        for files in commits:
            if len(files) > BULK:
                continue
            for f in files:
                self.count[f] += 1
                self.together[f].update(files - {f})
        self.near = defaultdict(set)
        for a, b in edges:
            self.near[a].add(b)
            self.near[b].add(a)

    def history(self, seed):
        return {f: n / self.count[seed] for f, n in self.together.get(seed, {}).items()}

    def dependency(self, seed):
        direct = self.near.get(seed, set())
        scores = {f: 0.5 for d in direct for f in self.near[d]}
        scores.update({f: 1.0 for f in direct})
        scores.pop(seed, None)
        return scores

    def combined(self, seed):
        h, d = self.history(seed), self.dependency(seed)
        return {f: W_HISTORY * h.get(f, 0) + W_DEPENDENCY * d.get(f, 0) for f in h.keys() | d.keys()}

def top(scores, k=5):
    return sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:k]

def evaluate(commits, edges, current, k=5):
    """commits oldest first. Learn from the first 80%, test on the newest 20% (recall@k)."""
    cut = int(len(commits) * 0.8)
    model = Model(commits[:cut], edges)
    popular = dict(model.count)
    methods = {"combined": model.combined, "history_only": model.history, "dependency_only": model.dependency,
               "most_changed_files": lambda s: {f: n for f, n in popular.items() if f != s}}
    total, cases = Counter(), 0
    for files in commits[cut:]:
        files = files & current
        if not 2 <= len(files) <= BULK:
            continue
        for seed in files:
            actual = files - {seed}
            cases += 1
            for name, method in methods.items():
                guess = {f for f, _ in top({f: s for f, s in method(seed).items() if f in current}, k)}
                total[name] += len(guess & actual) / len(actual)
    return {"k": k, "test_cases": cases, "train_commits": cut, "test_commits": len(commits) - cut,
            "recall": {n: round(total[n] / cases, 3) if cases else None for n in methods}}
