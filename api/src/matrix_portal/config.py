"""Portal app configuration — env-driven via MATRIX_PORTAL_ prefix."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class MatrixGatewayConfig(BaseModel):
    base_url: str = "http://localhost:5000"
    timeout_s: float = 10.0


class EmailConfig(BaseModel):
    # `console` logs the link to stdout — for dev. `resend` uses resend.com.
    provider: Literal["console", "resend"] = "console"
    resend_api_key: str | None = None
    from_address: str = "MATRIX <no-reply@matrix.local>"


class RateLimitConfig(BaseModel):
    # 3 magic-links per email per hour, 10 per IP per hour (M0 defaults).
    email_capacity: int = 3
    email_refill_per_second: float = 3 / 3600.0
    ip_capacity: int = 10
    ip_refill_per_second: float = 10 / 3600.0


class PortalConfig(BaseSettings):
    matrix_gateway: MatrixGatewayConfig = MatrixGatewayConfig()
    email: EmailConfig = EmailConfig()
    rate_limit: RateLimitConfig = RateLimitConfig()

    use_in_memory_store: bool = True
    # Public base URL of the *frontend* — where the user's browser sees the
    # portal (Next.js). The verify endpoint redirects here on success/error.
    portal_base_url: str = "http://localhost:3000"
    # Public base URL of *this API*. Magic-link emails embed this so the user
    # clicks through directly to the backend's verify handler.
    api_base_url: str = "http://localhost:8080"
    # Accept `Authorization: Bearer dev-<tenant>-<user>` when true. Tests + local only.
    allow_dev_auth: bool = False
    # When true, session cookie is set without Secure (for http://localhost dev).
    allow_insecure_cookies: bool = False

    model_config = SettingsConfigDict(
        env_prefix="MATRIX_PORTAL_",
        env_nested_delimiter="__",
        env_file=".env",
        extra="ignore",
    )
