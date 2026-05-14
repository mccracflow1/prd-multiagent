"""Unit tests for grafo_0.nodos.contenido_invalido."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_0.nodos.contenido_invalido import contenido_invalido, routing_contenido_invalido


# ---------------------------------------------------------------------------
# routing_contenido_invalido (pure)
# ---------------------------------------------------------------------------

def test_routing_abandono_returns_terminar():
    estado = {
        "feature_id": "f",
        "intentos_contenido_invalido": 1,
        "_respuesta_contenido_invalido": {"tipo": "ABANDONO"},
    }
    assert routing_contenido_invalido(estado) == "terminar_sin_artefactos"


def test_routing_max_intentos_returns_terminar():
    estado = {
        "feature_id": "f",
        "intentos_contenido_invalido": 3,
        "_respuesta_contenido_invalido": {"tipo": "CORRECCION"},
    }
    assert routing_contenido_invalido(estado) == "terminar_sin_artefactos"


def test_routing_correccion_returns_validar():
    estado = {
        "feature_id": "f",
        "intentos_contenido_invalido": 1,
        "_respuesta_contenido_invalido": {"tipo": "CORRECCION"},
    }
    assert routing_contenido_invalido(estado) == "validar_contenido"


def test_routing_non_dict_respuesta_defaults_to_validar():
    estado = {
        "feature_id": "f",
        "intentos_contenido_invalido": 1,
        "_respuesta_contenido_invalido": None,
    }
    assert routing_contenido_invalido(estado) == "validar_contenido"


# ---------------------------------------------------------------------------
# contenido_invalido node
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_contenido_invalido_increments_intentos():
    estado = {"feature_id": "feat-1", "intentos_contenido_invalido": 0}
    respuesta = {"tipo": "CORRECCION", "nueva_idea": "Nuevo contenido"}

    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()

    with (
        patch("grafo_0.nodos.contenido_invalido.crear_interrupt", new=AsyncMock(return_value="int-1")),
        patch("grafo_0.nodos.contenido_invalido.build_evento", return_value=MagicMock()),
        patch("grafo_0.nodos.contenido_invalido.ws_manager", mock_ws),
        patch("grafo_0.nodos.contenido_invalido.interrupt", return_value=respuesta),
    ):
        result = await contenido_invalido(estado)

    assert result["intentos_contenido_invalido"] == 1
    assert result["_respuesta_contenido_invalido"] == respuesta


@pytest.mark.asyncio
async def test_contenido_invalido_falls_back_on_mcp_error():
    estado = {"feature_id": "feat-1"}

    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()

    with (
        patch("grafo_0.nodos.contenido_invalido.crear_interrupt", new=AsyncMock(side_effect=RuntimeError("MCP down"))),
        patch("grafo_0.nodos.contenido_invalido.build_evento", return_value=MagicMock()),
        patch("grafo_0.nodos.contenido_invalido.ws_manager", mock_ws),
        patch("grafo_0.nodos.contenido_invalido.interrupt", return_value={}),
    ):
        result = await contenido_invalido(estado)

    # Falls back to local ID and doesn't raise
    assert result["intentos_contenido_invalido"] == 1
    mock_ws.broadcast.assert_awaited_once()
