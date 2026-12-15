from fastapi.testclient import TestClient

from app.server import app

client = TestClient(app)


def test_meta_and_summary():
    m = client.get("/api/meta").json()
    assert set(m["states"]) == {"MN", "IL", "WI", "IA"} and abs(sum(m["weights"].values()) - 1) < 1e-9
    s = client.get("/api/summary").json()
    assert "accounts" in s and "pending" in s
    assert len(s["accounts"]) + len(s["pending"]) == m["universe"]


def test_account_detail_and_markdown():
    s = client.get("/api/summary").json()
    if not s["accounts"]:
        return
    cid = s["accounts"][0]["id"]
    a = client.get(f"/api/accounts/{cid}").json()
    assert a["plan"]["outreach"] and a["plan"]["pilot"]["phases"]
    md = client.get(f"/api/accounts/{cid}/plan.md")
    assert md.status_code == 200 and "Strategic account plan" in md.text


def test_unknown_account_404():
    assert client.get("/api/accounts/nope").status_code == 404
    assert client.get("/").status_code == 200
