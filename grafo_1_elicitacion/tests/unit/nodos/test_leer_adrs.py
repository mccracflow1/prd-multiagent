"""Unit tests for grafo_1.nodos.leer_adrs."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, patch

from grafo_1.estado import estado_inicial


@pytest.mark.asyncio
async def test_leer_adrs_happy_path():
    from grafo_1.nodos.leer_adrs import leer_adrs

    estado = estado_inicial("feat-1", proyecto_id="proj-1")
    with patch("grafo_1.nodos.leer_adrs._leer_adrs", new_callable=AsyncMock) as mock_fn:
        mock_fn.return_value = [{"id": "adr-1"}]
        result = await leer_adrs(estado)

    assert result == {"adrs_contexto": [{"id": "adr-1"}]}
    mock_fn.assert_called_once_with(proyecto_id="proj-1", feature_id="feat-1")


@pytest.mark.asyncio
async def test_leer_adrs_graceful_fallback_on_exception():
    from grafo_1.nodos.leer_adrs import leer_adrs

    estado = estado_inicial("feat-1")
    with patch("grafo_1.nodos.leer_adrs._leer_adrs", new_callable=AsyncMock) as mock_fn:
        mock_fn.side_effect = RuntimeError("MCP down")
        result = await leer_adrs(estado)

    assert result == {"adrs_contexto": []}
