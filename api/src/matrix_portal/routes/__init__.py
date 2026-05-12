"""HTTP routers for the portal."""

from matrix_portal.routes.apps import router as apps_router
from matrix_portal.routes.auth import router as auth_router
from matrix_portal.routes.identity import router as identity_router
from matrix_portal.routes.models import router as models_router
from matrix_portal.routes.subscription import router as subscription_router

__all__ = [
    "apps_router",
    "auth_router",
    "identity_router",
    "models_router",
    "subscription_router",
]
