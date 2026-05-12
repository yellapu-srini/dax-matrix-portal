"""Auth domain types — magic-link tokens and sessions.

Kept separate from user/tenant domain so the store interface additions
stay focused. Every row carries `tenant_id` to stay consistent with the
partitioning invariant, even for magic links (where the tenant is
computed from the email domain at request time and baked into the token).
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class MagicLinkToken(BaseModel):
    """Single-use token hand-delivered via email.

    We never store the raw token — only its SHA-256 hash — so a leaked
    store dump can't be replayed. `token_hash` is hex-encoded.
    """

    token_hash: str
    email: str
    tenant_id: str
    user_id: str
    created_at: datetime
    expires_at: datetime
    consumed_at: datetime | None = None


class Session(BaseModel):
    """Opaque session row. Cookie carries the id; deleting the row logs out."""

    id: str
    tenant_id: str
    user_id: str
    email: str
    created_at: datetime
    expires_at: datetime
    last_seen_at: datetime


class ClaimedDomain(BaseModel):
    """Admin-claimed email domain → tenant mapping.

    Used at signup time: if `alice@acme.com` signs in and `acme.com` is a
    claimed domain, she lands in the `acme` tenant instead of a new
    personal tenant. This is the (c) onboarding rule from the plan.
    """

    domain: str
    tenant_id: str
    claimed_at: datetime
