"""In-memory `IPortalStore` — used in tests and M0 dev."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime

from matrix_portal.domain.auth import ClaimedDomain, MagicLinkToken, Session
from matrix_portal.domain.models import App, ModelPrefs, Subscription, Tenant, User


class InMemoryPortalStore:
    """Thread-unsafe (asyncio single-loop only). Do not share across processes."""

    def __init__(self) -> None:
        self._tenants: dict[str, Tenant] = {}
        self._users: dict[tuple[str, str], User] = {}
        self._subs: dict[str, Subscription] = {}
        self._prefs: dict[tuple[str, str], ModelPrefs] = {}
        self._apps: dict[tuple[str, str], App] = {}
        self._claimed_domains: dict[str, ClaimedDomain] = {}
        self._magic_links: dict[str, MagicLinkToken] = {}
        self._sessions: dict[str, Session] = {}

    # Tenants
    async def create_tenant(self, tenant: Tenant) -> Tenant:
        self._tenants[tenant.id] = deepcopy(tenant)
        return deepcopy(tenant)

    async def get_tenant(self, tenant_id: str) -> Tenant | None:
        t = self._tenants.get(tenant_id)
        return deepcopy(t) if t else None

    # Users
    async def create_user(self, user: User) -> User:
        self._users[(user.tenant_id, user.id)] = deepcopy(user)
        return deepcopy(user)

    async def get_user(self, tenant_id: str, user_id: str) -> User | None:
        u = self._users.get((tenant_id, user_id))
        return deepcopy(u) if u else None

    async def get_user_by_email(self, email: str) -> User | None:
        needle = email.lower()
        for u in self._users.values():
            if u.email.lower() == needle:
                return deepcopy(u)
        return None

    async def list_users(self, tenant_id: str) -> list[User]:
        return [deepcopy(u) for (tid, _), u in self._users.items() if tid == tenant_id]

    # Subscriptions
    async def get_subscription(self, tenant_id: str) -> Subscription | None:
        s = self._subs.get(tenant_id)
        return deepcopy(s) if s else None

    async def put_subscription(self, sub: Subscription) -> Subscription:
        self._subs[sub.tenant_id] = deepcopy(sub)
        return deepcopy(sub)

    # Prefs
    async def get_model_prefs(self, tenant_id: str, user_id: str) -> ModelPrefs | None:
        p = self._prefs.get((tenant_id, user_id))
        return deepcopy(p) if p else None

    async def put_model_prefs(self, prefs: ModelPrefs) -> ModelPrefs:
        self._prefs[(prefs.tenant_id, prefs.user_id)] = deepcopy(prefs)
        return deepcopy(prefs)

    # Apps
    async def create_app(self, app: App) -> App:
        self._apps[(app.tenant_id, app.id)] = deepcopy(app)
        return deepcopy(app)

    async def get_app(self, tenant_id: str, app_id: str) -> App | None:
        a = self._apps.get((tenant_id, app_id))
        return deepcopy(a) if a else None

    async def list_apps(self, tenant_id: str) -> list[App]:
        apps = [deepcopy(a) for (tid, _), a in self._apps.items() if tid == tenant_id]
        return sorted(apps, key=lambda a: a.created_at, reverse=True)

    async def update_app(self, app: App) -> App:
        key = (app.tenant_id, app.id)
        if key not in self._apps:
            raise KeyError(f"app {app.id} not found for tenant {app.tenant_id}")
        self._apps[key] = deepcopy(app)
        return deepcopy(app)

    # Claimed domains
    async def get_claimed_domain(self, domain: str) -> ClaimedDomain | None:
        c = self._claimed_domains.get(domain.lower())
        return deepcopy(c) if c else None

    async def put_claimed_domain(self, claim: ClaimedDomain) -> ClaimedDomain:
        normalised = claim.model_copy(update={"domain": claim.domain.lower()})
        self._claimed_domains[normalised.domain] = deepcopy(normalised)
        return deepcopy(normalised)

    # Magic-link tokens
    async def put_magic_link(self, token: MagicLinkToken) -> MagicLinkToken:
        self._magic_links[token.token_hash] = deepcopy(token)
        return deepcopy(token)

    async def get_magic_link(self, token_hash: str) -> MagicLinkToken | None:
        t = self._magic_links.get(token_hash)
        return deepcopy(t) if t else None

    async def mark_magic_link_consumed(
        self, token_hash: str, consumed_at: datetime
    ) -> None:
        existing = self._magic_links.get(token_hash)
        if existing is None:
            return
        self._magic_links[token_hash] = existing.model_copy(
            update={"consumed_at": consumed_at}
        )

    # Sessions
    async def create_session(self, session: Session) -> Session:
        self._sessions[session.id] = deepcopy(session)
        return deepcopy(session)

    async def get_session(self, session_id: str) -> Session | None:
        s = self._sessions.get(session_id)
        return deepcopy(s) if s else None

    async def touch_session(self, session_id: str, last_seen_at: datetime) -> None:
        existing = self._sessions.get(session_id)
        if existing is None:
            return
        self._sessions[session_id] = existing.model_copy(
            update={"last_seen_at": last_seen_at}
        )

    async def delete_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)
