"""Client for the `matrix` SDLC gateway.

Portal is the only caller of `POST /pipeline/start`. The shape here mirrors
`matrix.gateway.app.StartPipelineRequest` — changes there must be mirrored
here. The interface is narrow on purpose: one typed method + a testable
fake in the same module so tests never need an HTTP server.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

import httpx
from pydantic import BaseModel


class StartPipelineRequest(BaseModel):
    prd_id: str
    prd_title: str
    prd_markdown: str
    tenant_id: str
    model_prefs: dict[str, str] | None = None
    allowed_models: list[str] | None = None


class StartPipelineResponse(BaseModel):
    run_id: str
    status: str
    correlation_id: str


@runtime_checkable
class IMatrixGatewayClient(Protocol):
    async def start_pipeline(
        self, request: StartPipelineRequest
    ) -> StartPipelineResponse: ...


class HttpMatrixGatewayClient:
    """Production client — talks HTTP to the matrix gateway Cloud Run service."""

    def __init__(self, base_url: str, *, timeout_s: float = 10.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_s = timeout_s

    async def start_pipeline(
        self, request: StartPipelineRequest
    ) -> StartPipelineResponse:
        payload = {
            "prd": {
                "id": request.prd_id,
                "title": request.prd_title,
                "body_markdown": request.prd_markdown,
            },
            "tenant_id": request.tenant_id,
        }
        if request.model_prefs is not None:
            payload["model_prefs"] = request.model_prefs
        if request.allowed_models is not None:
            payload["allowed_models"] = request.allowed_models

        async with httpx.AsyncClient(timeout=self._timeout_s) as client:
            response = await client.post(
                f"{self._base_url}/pipeline/start", json=payload
            )
            response.raise_for_status()
            return StartPipelineResponse.model_validate(response.json())


class FakeMatrixGatewayClient:
    """Test double — records calls, returns canned responses."""

    def __init__(self, response: StartPipelineResponse | None = None) -> None:
        self._response = response or StartPipelineResponse(
            run_id="fake-run-1", status="pending", correlation_id="corr-1"
        )
        self.calls: list[StartPipelineRequest] = []

    async def start_pipeline(
        self, request: StartPipelineRequest
    ) -> StartPipelineResponse:
        self.calls.append(request)
        return self._response
