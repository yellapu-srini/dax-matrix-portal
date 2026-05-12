"""Magic-link auth: issuance, consumption, tenant routing, and session cookies.

Covers the real sign-in path (cookies) rather than the dev bearer shortcut.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from matrix_portal.app import create_app
from matrix_portal.auth_service import AuthService
from matrix_portal.config import PortalConfig
from matrix_portal.domain.auth import ClaimedDomain
from matrix_portal.integrations.email import RecordingEmailSender
from matrix_portal.integrations.matrix_gateway import FakeMatrixGatewayClient
from matrix_portal.stores import InMemoryPortalStore


def _extract_token(link: str) -> str:
    return parse_qs(urlparse(link).query)["token"][0]


def test_magic_link_request_returns_202_and_sends_email(
    client: TestClient, email_sender: RecordingEmailSender
) -> None:
    r = client.post("/api/auth/magic-link", json={"email": "alice@example.com"})
    assert r.status_code == 202
    assert len(email_sender.sent) == 1
    to, link = email_sender.sent[0]
    assert to == "alice@example.com"
    assert "token=" in link


def test_magic_link_request_for_unknown_email_still_returns_202(
    client: TestClient, email_sender: RecordingEmailSender
) -> None:
    # Never leak account existence — same 202 either way.
    r = client.post("/api/auth/magic-link", json={"email": "ghost@nowhere.org"})
    assert r.status_code == 202
    # A user is auto-provisioned so the follow-on verify works.
    assert len(email_sender.sent) == 1


def test_verify_sets_session_cookie_and_redirects_to_apps(
    client: TestClient, email_sender: RecordingEmailSender
) -> None:
    client.post("/api/auth/magic-link", json={"email": "alice@example.com"})
    _, link = email_sender.sent[0]
    token = _extract_token(link)

    r = client.get("/api/auth/verify", params={"token": token}, follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "http://testserver/"
    assert "matrix_portal_session" in r.cookies

    # Subsequent /api/me uses the cookie.
    me = client.get("/api/me")
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "alice@example.com"


def test_verify_with_invalid_token_redirects_to_login_error(
    client: TestClient,
) -> None:
    r = client.get(
        "/api/auth/verify", params={"token": "garbage"}, follow_redirects=False
    )
    assert r.status_code == 303
    assert r.headers["location"] == "http://testserver/login?error=invalid_link"
    assert "matrix_portal_session" not in r.cookies


def test_verify_rejects_reused_token(
    client: TestClient, email_sender: RecordingEmailSender
) -> None:
    client.post("/api/auth/magic-link", json={"email": "alice@example.com"})
    token = _extract_token(email_sender.sent[0][1])

    first = client.get(
        "/api/auth/verify", params={"token": token}, follow_redirects=False
    )
    assert first.status_code == 303
    assert first.headers["location"] == "http://testserver/"

    # Fresh client — no cookie carried over from the first verify.
    app = client.app
    with TestClient(app) as fresh:
        second = fresh.get(
            "/api/auth/verify", params={"token": token}, follow_redirects=False
        )
    assert second.headers["location"] == "http://testserver/login?error=invalid_link"


def test_logout_clears_cookie_and_subsequent_me_is_401(
    client: TestClient, email_sender: RecordingEmailSender
) -> None:
    client.post("/api/auth/magic-link", json={"email": "alice@example.com"})
    token = _extract_token(email_sender.sent[0][1])
    client.get("/api/auth/verify", params={"token": token}, follow_redirects=False)
    assert client.get("/api/me").status_code == 200

    r = client.post("/api/auth/logout")
    assert r.status_code == 200
    assert client.get("/api/me").status_code == 401


def test_magic_link_rate_limit_per_email(client: TestClient) -> None:
    # Config default: capacity=3 per email per hour.
    for _ in range(3):
        r = client.post("/api/auth/magic-link", json={"email": "alice@example.com"})
        assert r.status_code == 202
    r = client.post("/api/auth/magic-link", json={"email": "alice@example.com"})
    assert r.status_code == 429
    assert "email" in r.json()["detail"]


def test_claimed_domain_routes_user_into_shared_tenant(
    store: InMemoryPortalStore,
    gateway: FakeMatrixGatewayClient,
    email_sender: RecordingEmailSender,
    config: PortalConfig,
) -> None:
    # Seed the claim before anyone signs in.
    import asyncio

    asyncio.run(
        store.put_claimed_domain(
            ClaimedDomain(
                domain="acme.com",
                tenant_id="acme",
                claimed_at=datetime.now(UTC),
            )
        )
    )

    app = create_app(store=store, gateway=gateway, email_sender=email_sender, config=config)
    with TestClient(app) as c:
        c.post("/api/auth/magic-link", json={"email": "alice@acme.com"})
        token = _extract_token(email_sender.sent[0][1])
        c.get("/api/auth/verify", params={"token": token}, follow_redirects=False)
        me = c.get("/api/me").json()
    assert me["tenant"]["id"] == "acme"
    assert me["user"]["role"] == "owner"


def test_unclaimed_email_lands_in_personal_tenant(client: TestClient) -> None:
    client.post("/api/auth/magic-link", json={"email": "solo@nobody.dev"})
    token = _extract_token(client.app.state.email_sender.sent[0][1])
    client.get("/api/auth/verify", params={"token": token}, follow_redirects=False)
    me = client.get("/api/me").json()
    assert me["tenant"]["id"].startswith("personal-")
    assert me["user"]["role"] == "owner"


class _Clock:
    """Mutable clock for deterministic tests — advance via `tick`."""

    def __init__(self, start: datetime) -> None:
        self.current = start

    def __call__(self) -> datetime:
        return self.current

    def tick(self, delta: timedelta) -> None:
        self.current = self.current + delta


@pytest.mark.asyncio
async def test_expired_token_raises_invalid_magic_link(
    store: InMemoryPortalStore,
) -> None:
    from matrix_portal.auth_service import InvalidMagicLinkError

    clock = _Clock(datetime(2026, 1, 1, 12, 0, tzinfo=UTC))
    svc = AuthService(store, api_base_url="http://testserver", now=clock)
    issued = await svc.issue_magic_link("alice@example.com")
    clock.tick(timedelta(minutes=30))
    with pytest.raises(InvalidMagicLinkError):
        await svc.consume_magic_link(issued.raw_token)


@pytest.mark.asyncio
async def test_expired_session_is_evicted(store: InMemoryPortalStore) -> None:
    clock = _Clock(datetime(2026, 1, 1, tzinfo=UTC))
    svc = AuthService(store, api_base_url="http://testserver", now=clock)
    issued = await svc.issue_magic_link("alice@example.com")
    session = await svc.consume_magic_link(issued.raw_token)
    clock.tick(timedelta(days=365))
    assert await svc.get_active_session(session.id) is None
