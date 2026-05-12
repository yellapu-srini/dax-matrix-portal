"""Service-layer helpers that compose stores + integrations.

Keeps route handlers focused on HTTP shaping; anything that touches more
than one collection or both a store + an integration belongs here.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from fastapi import HTTPException

from matrix_portal.domain.models import (
    TIER_DEFAULTS,
    App,
    AppStatus,
    ModelPrefs,
    Subscription,
    Tier,
)
from matrix_portal.integrations.matrix_gateway import (
    IMatrixGatewayClient,
    StartPipelineRequest,
)
from matrix_portal.stores import IPortalStore


async def ensure_subscription(store: IPortalStore, tenant_id: str) -> Subscription:
    sub = await store.get_subscription(tenant_id)
    if sub is not None:
        return sub
    defaults = TIER_DEFAULTS[Tier.FREE]
    sub = Subscription(
        tenant_id=tenant_id,
        tier=Tier.FREE,
        apps_limit=int(defaults["apps_limit"]),  # type: ignore[arg-type]
        allowed_models=list(defaults["allowed_models"]),  # type: ignore[arg-type]
    )
    return await store.put_subscription(sub)


async def available_models(store: IPortalStore, tenant_id: str) -> list[str]:
    sub = await ensure_subscription(store, tenant_id)
    if sub.is_unrestricted():
        # Enterprise: no explicit allowlist. Return the union of every tier's
        # allowlist so the UI has something to show.
        catalog: set[str] = set()
        for defaults in TIER_DEFAULTS.values():
            catalog.update(defaults.get("allowed_models", []))  # type: ignore[arg-type]
        return sorted(catalog)
    return list(sub.allowed_models)


async def create_app_and_start_run(
    *,
    store: IPortalStore,
    gateway: IMatrixGatewayClient,
    tenant_id: str,
    user_id: str,
    name: str,
    prd_title: str,
    prd_markdown: str,
    per_run_overrides: dict[str, str] | None = None,
) -> App:
    # Enforce subscription apps limit (0 == unlimited).
    sub = await ensure_subscription(store, tenant_id)
    existing = await store.list_apps(tenant_id)
    if sub.apps_limit and len(existing) >= sub.apps_limit:
        raise HTTPException(
            status_code=402,
            detail=f"subscription tier '{sub.tier}' allows at most {sub.apps_limit} apps",
        )

    # Merge stored per-user prefs with per-run overrides (per-run wins).
    stored_prefs = await store.get_model_prefs(tenant_id, user_id)
    merged: dict[str, str] = dict(stored_prefs.prefs) if stored_prefs else {}
    if per_run_overrides:
        merged.update(per_run_overrides)

    app_id = str(uuid4())
    prd_id = f"prd-{app_id}"
    now = datetime.now(UTC)
    app = App(
        id=app_id,
        tenant_id=tenant_id,
        name=name,
        prd_id=prd_id,
        prd_markdown=prd_markdown,
        status=AppStatus.RUNNING,
        created_by=user_id,
        created_at=now,
    )
    await store.create_app(app)

    allowed = None if sub.is_unrestricted() else list(sub.allowed_models)
    response = await gateway.start_pipeline(
        StartPipelineRequest(
            prd_id=prd_id,
            prd_title=prd_title,
            prd_markdown=prd_markdown,
            tenant_id=tenant_id,
            model_prefs=merged or None,
            allowed_models=allowed,
        )
    )
    app.latest_run_id = response.run_id
    return await store.update_app(app)


async def update_model_prefs(
    *,
    store: IPortalStore,
    tenant_id: str,
    user_id: str,
    prefs: dict[str, str],
) -> ModelPrefs:
    # Gate every incoming pref against the tenant's allowlist. Rejecting at
    # save time is clearer than silently rewriting prefs at run time.
    sub = await ensure_subscription(store, tenant_id)
    if not sub.is_unrestricted():
        disallowed = [m for m in prefs.values() if m not in sub.allowed_models]
        if disallowed:
            raise HTTPException(
                status_code=403,
                detail={
                    "message": "one or more models are not in the tenant's subscription",
                    "disallowed": sorted(set(disallowed)),
                    "allowed": list(sub.allowed_models),
                },
            )
    record = ModelPrefs(
        tenant_id=tenant_id,
        user_id=user_id,
        prefs=prefs,
        updated_at=datetime.now(UTC),
    )
    return await store.put_model_prefs(record)
