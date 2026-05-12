"""Tenant subscription endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from matrix_portal.auth import Identity, current_identity, require_owner
from matrix_portal.domain.models import TIER_DEFAULTS, Subscription, Tier
from matrix_portal.services import ensure_subscription
from matrix_portal.stores import IPortalStore

router = APIRouter(prefix="/api/tenant", tags=["subscription"])


class UpgradeRequest(BaseModel):
    tier: Tier


@router.get("/subscription", response_model=Subscription)
async def get_subscription(
    request: Request,
    identity: Identity = Depends(current_identity),
) -> Subscription:
    store: IPortalStore = request.app.state.store
    return await ensure_subscription(store, identity.tenant_id)


@router.post("/subscription/upgrade", response_model=Subscription)
async def upgrade_subscription(
    body: UpgradeRequest,
    request: Request,
    identity: Identity = Depends(require_owner),
) -> Subscription:
    """Dev-only stub. Real flow: Stripe checkout → webhook → this path."""
    store: IPortalStore = request.app.state.store
    defaults = TIER_DEFAULTS[body.tier]
    sub = Subscription(
        tenant_id=identity.tenant_id,
        tier=body.tier,
        apps_limit=int(defaults["apps_limit"]),  # type: ignore[arg-type]
        allowed_models=list(defaults["allowed_models"]),  # type: ignore[arg-type]
    )
    return await store.put_subscription(sub)
