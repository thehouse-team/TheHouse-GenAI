"""The autouse guard blocks real HTTP but keeps ``MockTransport`` usable."""

from __future__ import annotations

import httpx
import pytest


def test_real_http_transport_is_rejected() -> None:
    with httpx.Client() as client, pytest.raises(RuntimeError, match="forbidden in tests"):
        client.get("https://example.invalid/health")


def test_mock_transport_still_works() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"path": request.url.path})

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        response = client.get("https://example.invalid/health")

    assert response.status_code == 200
    assert response.json() == {"path": "/health"}
