from collections import defaultdict

HALF_LIFE_DAYS, RECENT_DAYS, MIN_LINES, SUBSTANTIAL = 180, 180, 3, 3

def file_activity(history):
    """history rows: (path, contributor_id, commit_id, committed_at, additions, deletions).
    Ages are relative to the newest commit, so an inactive repository keeps its relative ranking."""
    newest = max((r[3] for r in history), default=None)
    out = {}
    for path, person, _, when, added, deleted in history:
        a = out.setdefault((path, person), dict(changes=0, last_changed_at=when, expertise=0.0))
        a["changes"] += 1
        a["last_changed_at"] = max(a["last_changed_at"], when)
        if added + deleted >= MIN_LINES:
            a["expertise"] += 0.5 ** ((newest - when).days / HALF_LIFE_DAYS)
    return out

def module_of(path):
    return "/".join(path.split("/")[:-1][:2]) or "(root)"

def summarize(rows, newest):
    """rows: (path, contributor_id, changes, last_changed_at, expertise)."""
    people = defaultdict(lambda: dict(expertise=0.0, changes=0, files=0))
    modules = defaultdict(lambda: defaultdict(lambda: dict(expertise=0.0, changes=0, recent=False)))
    for path, person, changes, last, exp in rows:
        p = people[person]
        p["expertise"] += exp
        p["changes"] += changes
        p["files"] += 1
        m = modules[module_of(path)][person]
        m["expertise"] += exp
        m["changes"] += changes
        m["recent"] = m["recent"] or (newest - last).days <= RECENT_DAYS
    top = {k: max((p[k] for p in people.values()), default=0) or 1 for k in ("expertise", "changes", "files")}
    board = sorted(({"contributor_id": i, **p, "score": round(100 * (
        .6 * p["expertise"] / top["expertise"] + .2 * p["changes"] / top["changes"]
        + .2 * p["files"] / top["files"]), 2)} for i, p in people.items()), key=lambda x: -x["score"])
    ownership = []
    for name, owners in sorted(modules.items()):
        total = sum(o["changes"] for o in owners.values())
        active = [i for i, o in owners.items() if o["recent"] and o["changes"] >= SUBSTANTIAL]
        ownership.append({"module": name, "single_recent_contributor": len(active) == 1,
            "owners": [{"contributor_id": i, "share": round(o["changes"] / total, 3),
                        "expertise": round(o["expertise"], 2)}
                       for i, o in sorted(owners.items(), key=lambda x: -x[1]["changes"])]})
    return board, ownership
