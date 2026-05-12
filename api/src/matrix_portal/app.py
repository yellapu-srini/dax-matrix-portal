"""FastAPI application for the MATRIX portal.

Composes the routers, wires a store + matrix-gateway client + auth
services onto `app.state`, and adds CORS for the Next.js dev server.
In tests, callers use `create_app(store=..., gateway=..., email_sender=...)`
to inject fakes.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from matrix_portal.auth_service import AuthService
from matrix_portal.config import PortalConfig
from matrix_portal.integrations.email import (
    ConsoleEmailSender,
    IEmailSender,
    ResendEmailSender,
)
from matrix_portal.integrations.matrix_gateway import (
    HttpMatrixGatewayClient,
    IMatrixGatewayClient,
)
from matrix_portal.rate_limit import TokenBucketLimiter
from matrix_portal.routes import (
    apps_router,
    auth_router,
    identity_router,
    models_router,
    subscription_router,
)
from matrix_portal.stores import InMemoryPortalStore, IPortalStore


def _select_email_sender(config: PortalConfig) -> IEmailSender:
    if config.email.provider == "resend":
        if not config.email.resend_api_key:
            raise RuntimeError("MATRIX_PORTAL_EMAIL__RESEND_API_KEY is required when provider=resend")
        return ResendEmailSender(
            api_key=config.email.resend_api_key,
            from_address=config.email.from_address,
        )
    return ConsoleEmailSender()


def create_app(
    *,
    store: IPortalStore | None = None,
    gateway: IMatrixGatewayClient | None = None,
    email_sender: IEmailSender | None = None,
    config: PortalConfig | None = None,
) -> FastAPI:
    config = config or PortalConfig()

    @asynccontextmanager
    async def lifespan(app: FastAPI):  # type: ignore[no-untyped-def]
        app.state.config = config
        app.state.store = store or InMemoryPortalStore()
        app.state.gateway = gateway or HttpMatrixGatewayClient(
            base_url=config.matrix_gateway.base_url,
            timeout_s=config.matrix_gateway.timeout_s,
        )
        app.state.email_sender = email_sender or _select_email_sender(config)
        app.state.auth_service = AuthService(
            app.state.store,
            api_base_url=config.api_base_url,
        )
        app.state.email_rate_limiter = TokenBucketLimiter(
            capacity=config.rate_limit.email_capacity,
            refill_per_second=config.rate_limit.email_refill_per_second,
        )
        app.state.ip_rate_limiter = TokenBucketLimiter(
            capacity=config.rate_limit.ip_capacity,
            refill_per_second=config.rate_limit.ip_refill_per_second,
        )
        yield

    app = FastAPI(
        title="MATRIX portal API",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(auth_router)
    app.include_router(identity_router)
    app.include_router(subscription_router)
    app.include_router(models_router)
    app.include_router(apps_router)
    return app


app = create_app()
