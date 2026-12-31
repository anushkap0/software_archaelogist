from datetime import datetime, timedelta
from app.services import cochange_service, contributor_service, technical_debt_service
from app.services.tree_sitter_service import structure

def test_cochange_jaccard_and_bulk_filter():
    commits = [{"a", "b"}, {"a", "b"}, {"a"}, {str(i) for i in range(40)}]
    assert cochange_service.cochange(commits) == [("a", "b", 2, 0.6667)]

def test_debt_ranks_complex_file_higher():
    low = {k: 1 for k in technical_debt_service.WEIGHTS}
    result = technical_debt_service.score({"low": low, "high": {k: 50 for k in low}})
    assert result["high"]["score"] > result["low"]["score"] and result["high"]["risk"] == "critical"

def test_expertise_decays_and_flags_single_owner():
    now = datetime(2026, 1, 1)
    history = [("m/a.py", 1, i, now, 5, 0) for i in range(3)] + [("m/a.py", 2, 9, now - timedelta(days=360), 5, 0)]
    activity = contributor_service.file_activity(history)
    assert activity[("m/a.py", 2)]["expertise"] == 0.25
    rows = [(p, c, a["changes"], a["last_changed_at"], a["expertise"]) for (p, c), a in activity.items()]
    board, modules = contributor_service.summarize(rows, now)
    assert board[0]["contributor_id"] == 1 and modules[0]["single_recent_contributor"]

def test_structure_counts_branches():
    assert structure("a.py", b"def f(x):\n    if x and x > 1:\n        return 1\n")["complexity"] == 2
