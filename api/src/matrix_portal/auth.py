"""Identity extraction for request handlers.

The `current_identity` dependency is the single seam handlers import. It
resolves in priority order:

1. **Session cookie** (`matrix_portal_session`) — the real flow, set by
   the magic-link verify endpoint.
2. **Dev bearer token** (`Authorization: Bearer dev-<tenant>-<user>`) —
   only accepted when `MATRIX_PORTAL_ALLOW_DEV_AUTH=true`. Used by tests
   and local dev until Google SSO lands.

This keeps production handlers unaware of how auth arrived.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import Cookie, Depends, Header, HTTPException, Request

from matrix_portal.auth_service import AuthService
from matrix_portal.domain.models import Role, Tenant, User
from matrix_portal.stores import IPortalStore

SESSION_COOKIE_NAME = "matrix_portal_session"


@dataclass(slots=True)
class Identity:
    tenant_id: str
    user_id: str


def _store_from(request: Request) -> IPortalStore:
    store: IPortalStore | None = getattr(request.app.state, "store", None)
    if store is None:
        raise HTTPException(status_code=503, detail="store not initialised")
    return store


def _auth_service_from(request: Request) -> AuthService:
    svc: AuthService | None = getattr(request.app.state, "auth_service", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="auth service not initialised")
    return svc


def _dev_auth_enabled(request: Request) -> bool:
    config = getattr(request.app.state, "config", None)
    return bool(getattr(config, "allow_dev_auth", False))


async def _dev_identity_from_bearer(
    request: Request, authorization: str
) -> Identity:
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="invalid auth header")
    token = authorization.split(" ", 1)[1].strip()
    if not token.startswith("dev-"):
        raise HTTPException(status_code=401, detail="invalid dev token")
    rest = token.removeprefix("dev-")
    parts = rest.split("-", 1)
    if len(parts) != 2 or not parts[0] or not parts[1]:
        raise HTTPException(status_code=401, detail="invalid dev token")
    tenant_id, user_id = parts

    store = _store_from(request)
    # Auto-provision tenant + user on first sight (dev convenience only).
    if await store.get_tenant(tenant_id) is None:
        await store.create_tenant(
            Tenant(id=tenant_id, name=tenant_id, created_at=datetime.now(UTC))
        )
    if await store.get_user(tenant_id, user_id) is None:
        await store.create_user(
            User(
                id=user_id,
                tenant_id=tenant_id,
                email=f"{user_id}@dev.local",
                role=Role.OWNER,
                created_at=datetime.now(UTC),
            )
        )
    return Identity(tenant_id=tenant_id, user_id=user_id)


async def current_identity(
    request: Request,
    session_cookie: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    authorization: str | None = Header(default=None),
) -> Identity:
    # 1. Session cookie (real flow).
    if session_cookie:
        svc = _auth_service_from(request)
        session = await svc.get_active_session(session_cookie)
        if session is not None:
            return Identity(tenant_id=session.tenant_id, user_id=session.user_id)
        # Cookie present but invalid/expired — fall through to bearer rather
        # than 401 immediately so E2E tests can mix modes.

    # 2. Dev bearer fallback — only when explicitly enabled.
    if authorization and _dev_auth_enabled(request):
        return await _dev_identity_from_bearer(request, authorization)

    raise HTTPException(status_code=401, detail="unauthenticated")


async def require_owner(
    request: Request,
    identity: Identity = Depends(current_identity),
) -> Identity:
    store = _store_from(request)
    user = await store.get_user(identity.tenant_id, identity.user_id)
    if user is None or user.role != Role.OWNER:
        raise HTTPException(status_code=403, detail="owner role required")
    return identity
