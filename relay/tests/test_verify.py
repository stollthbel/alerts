"""Endpoint behavior: secret verification + payload validation. No network."""
import pytest
from fastapi.testclient import TestClient

SECRET = "test-secret-123"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("SHARED_SECRET", SECRET)
    monkeypatch.setenv("DISCORD_WEBHOOK_URL", "https://discord.example/webhook")
    from relay import app as app_module

    async def fake_post(payload, cfg):
        fake_post.calls.append(payload)
        return 204

    fake_post.calls = []
    monkeypatch.setattr(app_module, "post_to_discord", fake_post)
    return TestClient(app_module.app), fake_post


def _valid_body(secret=SECRET):
    return {
        "secret": secret,
        "setup": "BRKR_MITI",
        "stage": "ENTRY",
        "symbol": "MNQ1!",
        "side": "SELL",
        "tf": "5",
        "entry": 19850.25,
        "stop": 19862.75,
        "risk_pts": 12.5,
        "t_2": 19788.0,
    }


def test_health(client):
    c, _ = client
    r = c.get("/healthz")
    assert r.status_code == 200 and r.json()["ok"] is True


def test_valid_payload_delivers(client):
    c, fake = client
    r = c.post("/tv", json=_valid_body())
    assert r.status_code == 200
    assert r.json()["delivered"] is True
    assert len(fake.calls) == 1


def test_bad_secret_rejected(client):
    c, fake = client
    r = c.post("/tv", json=_valid_body(secret="wrong"))
    assert r.status_code == 401
    assert fake.calls == []  # nothing posted to Discord


def test_malformed_json_rejected(client):
    c, fake = client
    r = c.post("/tv", content=b"{not valid json")
    assert r.status_code == 400
    assert fake.calls == []


def test_missing_required_field_rejected(client):
    c, fake = client
    body = _valid_body()
    del body["symbol"]
    r = c.post("/tv", json=body)
    assert r.status_code == 400
    assert fake.calls == []
