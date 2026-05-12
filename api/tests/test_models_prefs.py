"""Per-user model preferences — CRUD + subscription-gated validation."""
from __future__ import annotations

from fastapi.testclient import TestClient


def auth(tenant: str = "acme", user: str = "alice") -> dict[str, str]:
    return {"Authorization": f"Bearer dev-{tenant}-{user}"}


def test_default_available_models_match_free_tier(client: TestClient) -> None:
    r = client.get("/api/models/available", headers=auth())
    assert r.status_code == 200
    assert r.json()["models"] == ["claude-haiku-4-5-20251001"]


def test_get_prefs_returns_empty_map_initially(client: TestClient) -> None:
    r = client.get("/api/users/me/model_prefs", headers=auth())
    assert r.status_code == 200
    assert r.json()["prefs"] == {}


def test_put_prefs_rejects_model_outside_tier(client: TestClient) -> None:
    r = client.put(
        "/api/users/me/model_prefs",
        headers=auth(),
        json={"prefs": {"architect": "claude-opus-4-7"}},
    )
    assert r.status_code == 403
    detail = r.json()["detail"]
    assert "claude-opus-4-7" in detail["disallowed"]


def test_put_prefs_accepts_model_within_tier(client: TestClient) -> None:
    r = client.put(
        "/api/users/me/model_prefs",
        headers=auth(),
        json={"prefs": {"architect": "claude-haiku-4-5-20251001"}},
    )
    assert r.status_code == 200
    assert r.json()["prefs"]["architect"] == "claude-haiku-4-5-20251001"


def test_upgrading_tier_widens_allowed_models(client: TestClient) -> None:
    client.get("/api/me", headers=auth())  # auto-provision as owner
    r = client.post(
        "/api/tenant/subscription/upgrade",
        headers=auth(),
        json={"tier": "team"},
    )
    assert r.status_code == 200
    available = client.get("/api/models/available", headers=auth()).json()["models"]
    assert "claude-opus-4-7" in available

    # Now opus is permitted as a pref.
    r = client.put(
        "/api/users/me/model_prefs",
        headers=auth(),
        json={"prefs": {"architect": "claude-opus-4-7"}},
    )
    assert r.status_code == 200


def test_enterprise_tier_allows_any_model(client: TestClient) -> None:
    client.get("/api/me", headers=auth())
    client.post(
        "/api/tenant/subscription/upgrade",
        headers=auth(),
        json={"tier": "enterprise"},
    )
    r = client.put(
        "/api/users/me/model_prefs",
        headers=auth(),
        json={"prefs": {"architect": "some-exotic-model"}},
    )
    assert r.status_code == 200
