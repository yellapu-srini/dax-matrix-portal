"""Portal domain DTOs.

Every tenant-scoped entity carries `tenant_id` so downstream layers can
enforce partitioning even when the store implementation forgets.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class Tier(StrEnum):
    FREE = "free"
    PRO = "pro"
    TEAM = "team"
    ENTERPRISE = "enterprise"


# Subscription defaults — revisit with design partners before billing goes live.
TIER_DEFAULTS: dict[Tier, dict[str, object]] = {
    Tier.FREE: {
        "apps_limit": 1,
        "allowed_models": ["claude-haiku-4-5-20251001"],
    },
    Tier.PRO: {
        "apps_limit": 5,
        "allowed_models": ["claude-haiku-4-5-20251001", "claude-sonnet-4-6"],
    },
    Tier.TEAM: {
        "apps_limit": 25,
        "allowed_models": [
            "claude-haiku-4-5-20251001",
            "claude-sonnet-4-6",
            "claude-opus-4-7",
        ],
    },
    Tier.ENTERPRISE: {
        "apps_limit": 0,  # 0 = unlimited
        "allowed_models": [],  # empty = unrestricted
    },
}


class Tenant(BaseModel):
    id: str
    name: str
    region: str = "us-central1"
    created_at: datetime


class Role(StrEnum):
    OWNER = "owner"
    MEMBER = "member"


class User(BaseModel):
    id: str
    tenant_id: str
    email: str
    name: str = ""
    role: Role = Role.MEMBER
    created_at: datetime


class Subscription(BaseModel):
    tenant_id: str
    tier: Tier = Tier.FREE
    apps_limit: int = 1
    allowed_models: list[str] = Field(default_factory=list)
    # `allowed_models == []` means unrestricted (Enterprise / internal).

    def is_unrestricted(self) -> bool:
        return len(self.allowed_models) == 0


class ModelPrefs(BaseModel):
    """Per-user map of agent_name -> model id. Sparse."""

    tenant_id: str
    user_id: str
    prefs: dict[str, str] = Field(default_factory=dict)
    updated_at: datetime | None = None


class AppStatus(StrEnum):
    DRAFT = "draft"
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class App(BaseModel):
    id: str
    tenant_id: str
    name: str
    prd_id: str
    prd_markdown: str
    status: AppStatus = AppStatus.DRAFT
    latest_run_id: str | None = None
    created_by: str
    created_at: datetime


class AppSummary(BaseModel):
    id: str
    name: str
    status: AppStatus
    latest_run_id: str | None
    created_at: datetime
