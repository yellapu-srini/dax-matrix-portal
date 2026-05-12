"""Outbound email — abstracted so dev can console-log and prod can use Resend.

`IEmailSender.send_magic_link` is the only shape the auth flow depends on.
Swap the impl via config — never touch route handlers.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

import httpx

logger = logging.getLogger(__name__)


@runtime_checkable
class IEmailSender(Protocol):
    async def send_magic_link(self, *, to: str, link: str) -> None: ...


class ConsoleEmailSender:
    """Logs the magic link instead of sending an email. Dev / test only."""

    async def send_magic_link(self, *, to: str, link: str) -> None:
        logger.info("[DEV] magic link for %s -> %s", to, link)
        # Also print so devs running with default logging see it.
        print(f"[DEV] magic link for {to} -> {link}")


@dataclass(slots=True)
class RecordingEmailSender:
    """Test double — captures `(to, link)` pairs for assertions."""

    sent: list[tuple[str, str]] = field(default_factory=list)

    async def send_magic_link(self, *, to: str, link: str) -> None:
        self.sent.append((to, link))


@dataclass(slots=True)
class ResendEmailSender:
    """Production sender via resend.com HTTP API.

    Resend is fine to swap for SendGrid / Mailgun later — the interface is
    the only thing route handlers depend on.
    """

    api_key: str
    from_address: str
    subject: str = "Sign in to MATRIX"

    async def send_magic_link(self, *, to: str, link: str) -> None:
        html = (
            f"<p>Click to sign in:</p>"
            f'<p><a href="{link}">{link}</a></p>'
            f"<p>This link expires in 15 minutes.</p>"
        )
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "from": self.from_address,
                    "to": [to],
                    "subject": self.subject,
                    "html": html,
                },
            )
            response.raise_for_status()
