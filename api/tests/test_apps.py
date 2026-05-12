"""App creation proxies to matrix gateway with merged prefs + policy."""
from __future__ import annotations

from fastapi.testclient import TestClient
from matrix_portal.integrations.matrix_gateway import FakeMatrixGatewayClient


def auth(tenant: str = "acme", user: str = "alice") -> dict[str, str]:
    return {"Authorization": f"Bearer dev-{tenant}-{user}"}


def _valid_app_body(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "name": "pricing-v1",
        "prd_title": "Pricing v1",
        "prd_markdown": "# Goals\n\nShip pricing service.",
    }
    base.update(overrides)
    return base


def test_create_app_calls_gateway_with_tenant_and_allowed_models(
    client: TestClient, gateway: FakeMatrixGatewayClient
) -> None:
    r = client.post("/api/apps", headers=auth(), json=_valid_app_body())
    assert r.status_code == 201
    assert len(gateway.calls) == 1
    call = gateway.calls[0]
    assert call.tenant_id == "acme"
    # Free tier → allowed_models set explicitly.
    assert call.allowed_models == ["claude-haiku-4-5-20251001"]


def test_create_app_merges_stored_prefs_with_per_run_overrides(
    client: TestClient, gateway: FakeMatrixGatewayClient
) -> None:
    # Upgrade so prefs are allowed.
    client.get("/api/me", headers=auth())
    client.post(
        "/api/tenant/subscription/upgrade", headers=auth(), json={"tier": "team"}
    )
    # Store a per-user pref.
    client.put(
        "/api/users/me/model_prefs",
        headers=auth(),
        json={"prefs": {"architect": "claude-opus-4-7"}},
    )
    # Per-run override adds a different agent + overrides architect.
    body = _valid_app_body(
        model_overrides={
            "architect": "claude-sonnet-4-6",
            "developer": "claude-sonnet-4-6",
        }
    )
    r = client.post("/api/apps", headers=auth(), json=body)
    assert r.status_code == 201
    call = gateway.calls[-1]
    assert call.model_prefs == {
        "architect": "claude-sonnet-4-6",
        "developer": "claude-sonnet-4-6",
    }


def test_enterprise_tier_sends_none_allowed_models(
    client: TestClient, gateway: FakeMatrixGatewayClient
) -> None:
    client.get("/api/me", headers=auth())
    client.post(
        "/api/tenant/subscription/upgrade",
        headers=auth(),
        json={"tier": "enterprise"},
    )
    client.post("/api/apps", headers=auth(), json=_valid_app_body())
    call = gateway.calls[-1]
    # Unrestricted policy → the portal should not constrain matrix.
    assert call.allowed_models is None


def test_apps_limit_blocks_over_quota_creation(client: TestClient) -> None:
    # Free tier allows 1 app.
    first = client.post("/api/apps", headers=auth(), json=_valid_app_body())
    assert first.status_code == 201
    second = client.post(
        "/api/apps", headers=auth(), json=_valid_app_body(name="pricing-v2")
    )
    assert second.status_code == 402
    assert "at most 1 apps" in second.json()["detail"]


def test_listing_apps_is_tenant_scoped(client: TestClient) -> None:
    client.post("/api/apps", headers=auth("acme", "alice"), json=_valid_app_body())
    client.post(
        "/api/apps",
        headers=auth("globex", "bob"),
        json=_valid_app_body(name="other"),
    )
    acme_apps = client.get("/api/apps", headers=auth("acme", "alice")).json()
    assert len(acme_apps) == 1
    assert acme_apps[0]["name"] == "pricing-v1"


def test_get_unknown_app_returns_404(client: TestClient) -> None:
    r = client.get("/api/apps/nope", headers=auth())
    assert r.status_code == 404


def test_latest_run_id_is_captured_from_gateway(
    client: TestClient, gateway: FakeMatrixGatewayClient
) -> None:
    r = client.post("/api/apps", headers=auth(), json=_valid_app_body())
    assert r.json()["latest_run_id"] == "fake-run-1"
