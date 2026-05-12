"""Auth token shape + auto-provisioning + /api/me."""
from __future__ import annotations

from fastapi.testclient import TestClient


def auth(tenant: str = "acme", user: str = "alice") -> dict[str, str]:
    return {"Authorization": f"Bearer dev-{tenant}-{user}"}


def test_health_is_unauthenticated(client: TestClient) -> None:
    assert client.get("/health").status_code == 200


def test_me_requires_bearer_token(client: TestClient) -> None:
    assert client.get("/api/me").status_code == 401


def test_me_rejects_malformed_token(client: TestClient) -> None:
    r = client.get("/api/me", headers={"Authorization": "Bearer not-dev-format"})
    assert r.status_code == 401


def test_me_auto_provisions_tenant_user_and_subscription(client: TestClient) -> None:
    r = client.get("/api/me", headers=auth("acme", "alice"))
    assert r.status_code == 200
    body = r.json()
    assert body["tenant"]["id"] == "acme"
    assert body["user"]["id"] == "alice"
    assert body["user"]["role"] == "owner"
    assert body["subscription"]["tier"] == "free"
    assert body["subscription"]["apps_limit"] == 1


def test_two_tenants_are_isolated(client: TestClient) -> None:
    client.get("/api/me", headers=auth("acme", "alice"))
    client.get("/api/me", headers=auth("globex", "bob"))
    r = client.get("/api/me", headers=auth("acme", "alice"))
    assert r.json()["tenant"]["id"] == "acme"
    r = client.get("/api/me", headers=auth("globex", "bob"))
    assert r.json()["tenant"]["id"] == "globex"
