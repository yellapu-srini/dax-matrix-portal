"""Magic-link auth endpoints.

Flow:
    POST /api/auth/magic-link  { email } → 202 Accepted (always, even for
                                             unknown emails — never leak
                                             account existence)
    GET  /api/auth/verify?token=...      → sets httpOnly session cookie,
                                             redirects to `/apps`
    POST /api/auth/logout                → clears cookie + session row

Rate limits: 3 / email / hour and 10 / IP / hour on the magic-link mint.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr
from starlette.responses import RedirectResponse

from matrix_portal.auth import SESSION_COOKIE_NAME, current_identity
from matrix_portal.auth_service import AuthService, InvalidMagicLinkError
from matrix_portal.integrations.email import IEmailSender
from matrix_portal.rate_limit import TokenBucketLimiter

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["auth"])


class MagicLinkRequest(BaseModel):
    email: EmailStr


def _client_ip(request: Request) -> str:
    # Cloud Run sets `X-Forwarded-For`; first entry is the original client.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/magic-link", status_code=202)
async def request_magic_link(body: MagicLinkRequest, request: Request) -> dict[str, str]:
    svc: AuthService = request.app.state.auth_service
    email_limiter: TokenBucketLimiter = request.app.state.email_rate_limiter
    ip_limiter: TokenBucketLimiter = request.app.state.ip_rate_limiter
    email_sender: IEmailSender = request.app.state.email_sender

    email_key = body.email.lower()
    ip_key = _client_ip(request)
    if not email_limiter.try_consume(email_key):
        raise HTTPException(status_code=429, detail="too many requests for this email")
    if not ip_limiter.try_consume(ip_key):
        raise HTTPException(status_code=429, detail="too many requests from this ip")

    issued = await svc.issue_magic_link(email_key)
    try:
        await email_sender.send_magic_link(to=email_key, link=issued.link)
    except Exception:
        logger.exception("failed to send magic link to %s", email_key)
        # Same response either way — never leak whether send succeeded.

    return {"status": "accepted"}


@router.get("/verify")
async def verify_magic_link(token: str, request: Request) -> RedirectResponse:
    svc: AuthService = request.app.state.auth_service
    config = request.app.state.config
    portal_url = config.portal_base_url.rstrip("/")
    try:
        session = await svc.consume_magic_link(token)
    except InvalidMagicLinkError:
        # Generic error — don't leak whether the token existed, expired, or
        # was already used.
        return RedirectResponse(
            url=f"{portal_url}/login?error=invalid_link", status_code=303
        )

    response = RedirectResponse(url=f"{portal_url}/", status_code=303)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session.id,
        httponly=True,
        secure=not bool(getattr(config, "allow_insecure_cookies", False)),
        samesite="lax",
        max_age=int((session.expires_at - session.created_at).total_seconds()),
        path="/",
    )
    return response


@router.post("/logout")
async def logout(request: Request, response: Response) -> dict[str, str]:
    svc: AuthService = request.app.state.auth_service
    cookie_value = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_value:
        await svc.revoke_session(cookie_value)
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    return {"status": "ok"}


# Re-export so `from matrix_portal.routes import auth_router` works without
# circular import via the package __init__.
__all__ = ["current_identity", "router"]
