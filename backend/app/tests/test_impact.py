from app.services.impact_service import Model, evaluate, top

def test_ranks_history_above_unrelated():
    model = Model([{"a", "b"}] * 3 + [{"a", "c"}], [("a", "d")])
    assert [f for f, _ in top(model.combined("a"))] == ["b", "d", "c"]

def test_evaluation_uses_only_past_commits():
    commits = [{"a", "b"}] * 8 + [{"a", "c"}] * 2
    result = evaluate(commits, [], {"a", "b", "c"}, k=1)
    assert result["test_cases"] == 4 and result["recall"]["history_only"] == 0
