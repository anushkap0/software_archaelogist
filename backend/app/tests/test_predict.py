from app.services.parse_cache import ParseCache

def test_new_endpoints_on_demo(client):
    rid = client.post("/api/demo/load").json()["id"]
    base = f"/api/repositories/{rid}"
    assert client.get(f"{base}/bug-hotspots").json()["available"] is False
    order = [f["path"] for f in client.get(f"{base}/onboarding").json()]
    assert order.index("shop/core/db.py") < order.index("shop/users/models.py")
    risk = client.post(f"{base}/pr-risk", json={"files": ["shop/orders/service.py", "nope"]}).json()
    assert "shop/payments/gateway.py" in risk["possibly_missing"] and risk["unknown_files"] == ["nope"]

def test_parse_cache_reuses_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv("CACHE_DIR", str(tmp_path))
    first = ParseCache(1); first.parse("a.py", b"import os\n"); first.save()
    second = ParseCache(1)
    assert second.parse("a.py", b"import os\n")[0] == ["os"] and second.hits == 1
