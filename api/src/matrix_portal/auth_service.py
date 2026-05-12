"""Magic-link auth service — tenant routing, token lifecycle, sessions.

Separate from the HTTP dependency (`auth.py`) so route handlers stay thin
and tests don't need a TestClient. Every mutating operation takes an
injected `now()` callable to keep tests deterministic.
"""

from __future__ import annotations

import hashlib
import re
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from matrix_portal.domain.auth import MagicLinkToken, Session
from matrix_portal.domain.models import Role, Tenant, User
from matrix_portal.stores import IPortalStore

MAGIC_LINK_TTL = timedelta(minutes=15)
SESSION_TTL = timedelta(days=30)


def _default_now() -> datetime:
    return datetime.now(UTC)


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _tenant_id_from_domain(domain: str) -> str:
    # First DNS label, slugified. Keeps tenant ids short + readable: "acme.com" → "acme".
    head = domain.split(".", 1)[0].lower()
    slug = re.sub(r"[^a-z0-9]+", "-", head).strip("-")
    return slug or "tenant"


def _personal_tenant_id(email: str) -> str:
    # Stable, email-derived id for personal tenants (one tenant per email).
    token = hashlib.sha256(email.lower().encode("utf-8")).hexdigest()[:12]
    return f"personal-{token}"


@dataclass(slots=True)
class MagicLinkIssued:
    raw_token: str
    link: str


class AuthService:
    """Handles: resolve-or-provision user, mint token, consume token, sessions."""

    def __init__(
        self,
        store: IPortalStore,
        *,
        api_base_url: str,
        now: Callable[[], datetime] = _default_now,
    ) -> None:
        self._store = store
        # The emailed link must point at *this API* — `/api/auth/verify` sets
        # the session cookie and redirects the browser to the frontend.
        self._api_base_url = api_base_url.rstrip("/")
        self._now = now

    # ── Provisioning ──────────────────────────────────────────────────────

    async def _resolve_tenant_for_email(self, email: str) -> Tenant:
        """Route a brand-new email to a claimed tenant or a personal one."""
        domain = email.split("@", 1)[1].lower() if "@" in email else ""
        if domain:
            claim = await self._store.get_claimed_domain(domain)
            if claim is not None:
                existing = await self._store.get_tenant(claim.tenant_id)
                if existing is not None:
                    return existing
                # Claim references a tenant that doesn't exist yet — create it.
                return await self._store.create_tenant(
                    Tenant(
                        id=claim.tenant_id,
                        name=claim.tenant_id,
                        created_at=self._now(),
                    )
                )
        personal_id = _personal_tenant_id(email)
        existing = await self._store.get_tenant(personal_id)
        if existing is not None:
            return existing
        return await self._store.create_tenant(
            Tenant(id=personal_id, name=email, created_at=self._now())
        )

    async def _resolve_or_create_user(self, email: str) -> User:
        existing = await self._store.get_user_by_email(email)
        if existing is not None:
            return existing
        tenant = await self._resolve_tenant_for_email(email)
        # First user in a tenant is the owner; subsequent are members.
        members = await self._store.list_users(tenant.id)
        role = Role.OWNER if not members else Role.MEMBER
        return await self._store.create_user(
            User(
                id=str(uuid4()),
                tenant_id=tenant.id,
                email=email.lower(),
                role=role,
                created_at=self._now(),
            )
        )

    # ── Magic link ────────────────────────────────────────────────────────

    async def issue_magic_link(self, email: str) -> MagicLinkIssued:
        email = email.strip().lower()
        user = await self._resolve_or_create_user(email)
        raw = secrets.token_urlsafe(32)
        now = self._now()
        await self._store.put_magic_link(
            MagicLinkToken(
                token_hash=_hash_token(raw),
                email=email,
                tenant_id=user.tenant_id,
                user_id=user.id,
                created_at=now,
                expires_at=now + MAGIC_LINK_TTL,
            )
        )
        link = f"{self._api_base_url}/api/auth/verify?token={raw}"
        return MagicLinkIssued(raw_token=raw, link=link)

    async def consume_magic_link(self, raw_token: str) -> Session:
        """Validate + single-use the token, then mint a session.

        Raises `InvalidMagicLinkError` on any failure — callers render the
        same generic error so token shape probing is not informative.
        """
        token_hash = _hash_token(raw_token)
        record = await self._store.get_magic_link(token_hash)
        if record is None:
            raise InvalidMagicLinkError("unknown token")
        now = self._now()
        if record.consumed_at is not None:
            raise InvalidMagicLinkError("token already used")
        if now >= record.expires_at:
            raise InvalidMagicLinkError("token expired")
        await self._store.mark_magic_link_consumed(token_hash, now)
        session = await self._store.create_session(
            Session(
                id=secrets.token_urlsafe(32),
                tenant_id=record.tenant_id,
                user_id=record.user_id,
                email=record.email,
                created_at=now,
                expires_at=now + SESSION_TTL,
                last_seen_at=now,
            )
        )
        return session

    # ── Session lifecycle ─────────────────────────────────────────────────

    async def get_active_session(self, session_id: str) -> Session | None:
        session = await self._store.get_session(session_id)
        if session is None:
            return None
        now = self._now()
        if now >= session.expires_at:
            await self._store.delete_session(session_id)
            return None
        await self._store.touch_session(session_id, now)
        return session

    async def revoke_session(self, session_id: str) -> None:
        await self._store.delete_session(session_id)


class InvalidMagicLinkError(Exception):
    """Raised by `consume_magic_link` for any invalid/expired/consumed token."""
