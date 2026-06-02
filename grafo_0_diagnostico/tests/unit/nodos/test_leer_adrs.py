"""Unit tests for grafo_0.nodos.leer_adrs."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from grafo_0.nodos.leer_adrs import leer_adrs


@pytest.mark.asyncio
async def test_leer_adrs_populates_adrs_contexto():
    estado = {"feature_id": "feat-1", "proyecto_id": "proj-1"}
    mock_adrs = [{"id": "adr-1", "titulo": "Usar PostgreSQL"}]

    with patch("grafo_0.nodos.leer_adrs._leer_adrs", new=AsyncMock(return_value=mock_adrs)):
        result = await leer_adrs(estado)

    assert result == {"adrs_contexto": mock_adrs}


@pytest.mark.asyncio
async def test_leer_adrs_returns_empty_on_failure():
    estado = {"feature_id": "feat-1", "proyecto_id": "proj-1"}

    with patch("grafo_0.nodos.leer_adrs._leer_adrs", new=AsyncMock(side_effect=RuntimeError("MCP down"))):
        result = await leer_adrs(estado)

    assert result == {"adrs_contexto": []}


@pytest.mark.asyncio
async def test_leer_adrs_empty_proyecto_id():
    estado = {"feature_id": "feat-1"}  # no proyecto_id

    with patch("grafo_0.nodos.leer_adrs._leer_adrs", new=AsyncMock(return_value=[])) as mock:
        result = await leer_adrs(estado)
        mock.assert_awaited_once_with("")

    assert result == {"adrs_contexto": []}
