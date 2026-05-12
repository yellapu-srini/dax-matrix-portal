"""Apps catalogue + pipeline kickoff."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from matrix_portal.auth import Identity, current_identity
from matrix_portal.domain.models import App, AppSummary
from matrix_portal.integrations.matrix_gateway import IMatrixGatewayClient
from matrix_portal.services import create_app_and_start_run
from matrix_portal.stores import IPortalStore

router = APIRouter(prefix="/api/apps", tags=["apps"])


class CreateAppRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    prd_title: str = Field(min_length=1, max_length=200)
    prd_markdown: str = Field(min_length=1)
    # Per-run override on top of stored per-user prefs; per-run wins.
    model_overrides: dict[str, str] | None = None


@router.get("", response_model=list[AppSummary])
async def list_apps(
    request: Request,
    identity: Identity = Depends(current_identity),
) -> list[AppSummary]:
    store: IPortalStore = request.app.state.store
    apps = await store.list_apps(identity.tenant_id)
    return [
        AppSummary(
            id=a.id,
            name=a.name,
            status=a.status,
            latest_run_id=a.latest_run_id,
            created_at=a.created_at,
        )
        for a in apps
    ]


@router.post("", response_model=App, status_code=201)
async def create_app(
    body: CreateAppRequest,
    request: Request,
    identity: Identity = Depends(current_identity),
) -> App:
    store: IPortalStore = request.app.state.store
    gateway: IMatrixGatewayClient = request.app.state.gateway
    return await create_app_and_start_run(
        store=store,
        gateway=gateway,
        tenant_id=identity.tenant_id,
        user_id=identity.user_id,
        name=body.name,
        prd_title=body.prd_title,
        prd_markdown=body.prd_markdown,
        per_run_overrides=body.model_overrides,
    )


@router.get("/{app_id}", response_model=App)
async def get_app(
    app_id: str,
    request: Request,
    identity: Identity = Depends(current_identity),
) -> App:
    store: IPortalStore = request.app.state.store
    app = await store.get_app(identity.tenant_id, app_id)
    if app is None:
        raise HTTPException(status_code=404, detail=f"app {app_id} not found")
    return app
