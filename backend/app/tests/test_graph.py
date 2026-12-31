from app.services.dependency_service import build_graph, cycles, graph_metrics
from app.services.importance_service import score
from app.services.tree_sitter_service import extract_imports

SOURCES = {
    "pkg/a.py": b"from . import b\nimport os\n", "pkg/b.py": b"from pkg.a import thing\n",
    "web/x.ts": b"import {y} from './y'\n", "web/y.js": b"const x = 1\n",
    "src/com/A.java": b"import com.B;\nclass A {}", "src/com/B.java": b"class B {}",
    "c/m.cpp": b'#include "m.h"\n#include <vector>\n', "c/m.h": b"",
}

def test_pipeline():
    g = build_graph({p: extract_imports(p, s) for p, s in SOURCES.items()})
    assert set(g.edges) == {("pkg/a.py", "pkg/b.py"), ("pkg/b.py", "pkg/a.py"), ("web/x.ts", "web/y.js"),
                            ("src/com/A.java", "src/com/B.java"), ("c/m.cpp", "c/m.h")}
    assert cycles(g) == [["pkg/a.py", "pkg/b.py"]]
    metrics = graph_metrics(g)
    for m in metrics.values():
        m.update(change_count=1, author_count=1)
    result = score(metrics)
    assert all(0 <= r["importance"] <= 100 for r in result.values())
    assert result["web/y.js"]["importance"] > result["web/x.ts"]["importance"]
