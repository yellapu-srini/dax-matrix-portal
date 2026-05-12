"""`/api/me` — session introspection."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from matrix_portal.auth import Identity, current_identity
from matrix_portal.domain.models import Subscription, Tenant, User
from matrix_portal.services import ensure_subscription
from matrix_portal.stores import IPortalStore

router = APIRouter(prefix="/api", tags=["identity"])


class MeResponse(BaseModel):
    user: User
    tenant: Tenant
    subscription: Subscription


@router.get("/me", response_model=MeResponse)
async def me(
    request: Request,
    identity: Identity = Depends(current_identity),
) -> MeResponse:
    store: IPortalStore = request.app.state.store
    user = await store.get_user(identity.tenant_id, identity.user_id)
    tenant = await store.get_tenant(identity.tenant_id)
    if user is None or tenant is None:
        raise HTTPException(status_code=404, detail="identity not found")
    sub = await ensure_subscription(store, identity.tenant_id)
    return MeResponse(user=user, tenant=tenant, subscription=sub)
