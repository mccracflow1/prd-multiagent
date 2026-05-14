"""Shared fixtures for herramientas unit tests."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.fixture()
def mock_span() -> MagicMock:
    span = MagicMock()
    span.__enter__ = MagicMock(return_value=span)
    span.__exit__ = MagicMock(return_value=False)
    return span


@pytest.fixture()
def mock_tracer(mock_span: MagicMock) -> MagicMock:
    tracer = MagicMock()
    tracer.start_as_current_span.return_value = mock_span
    return tracer


@pytest.fixture()
def mock_mcp(mocker: "pytest_mock.MockerFixture") -> AsyncMock:  # type: ignore[name-defined]
    """Patches mcp_client.call_tool globally for herramientas tests."""
    return mocker.patch(
        "grafo_2.herramientas.mcp_cliente.mcp_client.call_tool",
        new_callable=AsyncMock,
    )
