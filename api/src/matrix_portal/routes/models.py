"""Model catalogue + per-user model preferences."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from matrix_portal.auth import Identity, current_identity
from matrix_portal.domain.models import ModelPrefs
from matrix_portal.services import available_models, update_model_prefs
from matrix_portal.stores import IPortalStore

router = APIRouter(prefix="/api", tags=["models"])


class AvailableModelsResponse(BaseModel):
    models: list[str]


class PutModelPrefsRequest(BaseModel):
    prefs: dict[str, str]


@router.get("/models/available", response_model=AvailableModelsResponse)
async def get_available_models(
    request: Request,
    identity: Identity = Depends(current_identity),
) -> AvailableModelsResponse:
    store: IPortalStore = request.app.state.store
    return AvailableModelsResponse(
        models=await available_models(store, identity.tenant_id)
    )


@router.get("/users/me/model_prefs", response_model=ModelPrefs)
async def get_prefs(
    request: Request,
    identity: Identity = Depends(current_identity),
) -> ModelPrefs:
    store: IPortalStore = request.app.state.store
    prefs = await store.get_model_prefs(identity.tenant_id, identity.user_id)
    if prefs is None:
        return ModelPrefs(
            tenant_id=identity.tenant_id, user_id=identity.user_id, prefs={}
        )
    return prefs


@router.put("/users/me/model_prefs", response_model=ModelPrefs)
async def put_prefs(
    body: PutModelPrefsRequest,
    request: Request,
    identity: Identity = Depends(current_identity),
) -> ModelPrefs:
    store: IPortalStore = request.app.state.store
    return await update_model_prefs(
        store=store,
        tenant_id=identity.tenant_id,
        user_id=identity.user_id,
        prefs=body.prefs,
    )
