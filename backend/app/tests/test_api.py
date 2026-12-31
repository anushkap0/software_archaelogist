import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.database import Base, get_db
from app.main import app
from app.services.github_url import parse_github_url

@pytest.fixture
def client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    Session = sessionmaker(engine, expire_on_commit=False)
    def override():
        with Session() as s:
            yield s
    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()

def test_valid_url():
    assert parse_github_url("https://github.com/Pallets/Flask.git") == ("pallets", "flask")

@pytest.mark.parametrize("url", ["http://github.com/a/b", "https://evil.com/a/b",
                                 "https://github.com/a/..", "https://github.com/a/b/tree/main"])
def test_invalid_url(url):
    with pytest.raises(ValueError):
        parse_github_url(url)

def test_analyze_queues_once(client):
    body = {"url": "https://github.com/pallets/flask"}
    first = client.post("/api/repositories/analyze", json=body)
    assert first.status_code == 202 and first.json()["status"] == "pending"
    assert client.post("/api/repositories/analyze", json=body).json()["id"] == first.json()["id"]
    assert client.get("/api/repositories/1/status").status_code == 200
    assert client.get("/api/repositories/99").status_code == 404

def test_demo_end_to_end(client):
    rid = client.post("/api/demo/load").json()["id"]
    assert client.post("/api/demo/load").json()["id"] == rid
    base = f"/api/repositories/{rid}"
    for part in ["overview", "files", "importance", "dependencies", "cochange", "technical-debt", "contributors", "timeline", "insights"]:
        assert client.get(f"{base}/{part}").status_code == 200, part
    assert client.get(f"{base}/cochange").json()["pairs"]
    assert client.get(f"{base}/dependencies").json()["cycles"]
    assert len(client.get(f"{base}/timeline").json()["snapshots"]) == 4
    assert {"circular_dependency", "strong_cochange"} <= {i["rule"] for i in client.get(f"{base}/insights").json()}
