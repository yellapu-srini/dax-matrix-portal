"""Shared fixtures — a FastAPI TestClient backed by in-memory deps."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from matrix_portal.app import create_app
from matrix_portal.config import PortalConfig
from matrix_portal.integrations.email import RecordingEmailSender
from matrix_portal.integrations.matrix_gateway import FakeMatrixGatewayClient
from matrix_portal.stores import InMemoryPortalStore


@pytest.fixture
def store() -> InMemoryPortalStore:
    return InMemoryPortalStore()


@pytest.fixture
def gateway() -> FakeMatrixGatewayClient:
    return FakeMatrixGatewayClient()


@pytest.fixture
def email_sender() -> RecordingEmailSender:
    return RecordingEmailSender()


@pytest.fixture
def config() -> PortalConfig:
    # Tests use dev bearer auth by default; real flow is covered in auth tests.
    return PortalConfig(
        allow_dev_auth=True,
        allow_insecure_cookies=True,
        portal_base_url="http://testserver",
    )


@pytest.fixture
def client(
    store: InMemoryPortalStore,
    gateway: FakeMatrixGatewayClient,
    email_sender: RecordingEmailSender,
    config: PortalConfig,
) -> Iterator[TestClient]:
    app = create_app(
        store=store,
        gateway=gateway,
        email_sender=email_sender,
        config=config,
    )
    with TestClient(app) as c:
        yield c
