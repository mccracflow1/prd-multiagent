"""Unit tests for grafo_0.nodos.revisar_comprension."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_0.nodos.revisar_comprension import revisar_comprension, routing_revisar_comprension


# ---------------------------------------------------------------------------
# routing_revisar_comprension
# ---------------------------------------------------------------------------

def test_routing_aprobacion_returns_señalizar_elicitando():
    estado = {"feature_id": "feat-1", "comprension_aprobada": True}
    assert routing_revisar_comprension(estado) == "señalizar_elicitando"


def test_routing_abandono_returns_terminar():
    estado = {"feature_id": "feat-1", "comprension_aprobada": False, "fase_actual": "TERMINADO_SIN_ARTEFACTOS"}
    assert routing_revisar_comprension(estado) == "terminar_sin_artefactos"


def test_routing_correccion_returns_aplicar_corr_comp():
    estado = {"feature_id": "feat-1", "comprension_aprobada": False, "fase_actual": "FASE_1"}
    assert routing_revisar_comprension(estado) == "aplicar_corr_comp"


# ---------------------------------------------------------------------------
# revisar_comprension node
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_revisar_comprension_aprobacion():
    estado = {"feature_id": "feat-1", "interrupt_id_comp": "int-comp-1"}
    respuesta = {"tipo": "APROBACION", "payload": {}}

    with patch("grafo_0.nodos.revisar_comprension.interrupt", return_value=respuesta):
        result = await revisar_comprension(estado)

    assert result == {"comprension_aprobada": True}


@pytest.mark.asyncio
async def test_revisar_comprension_abandono():
    estado = {"feature_id": "feat-1", "interrupt_id_comp": "int-comp-1"}
    respuesta = {"tipo": "ABANDONO", "payload": {}}

    with patch("grafo_0.nodos.revisar_comprension.interrupt", return_value=respuesta):
        result = await revisar_comprension(estado)

    assert result["fase_actual"] == "TERMINADO_SIN_ARTEFACTOS"
    assert result["comprension_aprobada"] is False


@pytest.mark.asyncio
async def test_revisar_comprension_correccion():
    estado = {"feature_id": "feat-1", "interrupt_id_comp": "int-comp-1"}
    respuesta = {"tipo": "CORRECCION", "payload": {"correcciones": "Revisar la sección de risks"}}

    with patch("grafo_0.nodos.revisar_comprension.interrupt", return_value=respuesta):
        result = await revisar_comprension(estado)

    assert result["correcciones_comp"] == "Revisar la sección de risks"
    assert result["comprension_aprobada"] is False


@pytest.mark.asyncio
async def test_revisar_comprension_tipo_no_reconocido_emits_recordatorio():
    estado = {"feature_id": "feat-1", "interrupt_id_comp": "int-comp-1"}
    respuesta = {"tipo": "UNKNOWN_TYPE", "payload": {}}

    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()

    with (
        patch("grafo_0.nodos.revisar_comprension.interrupt", return_value=respuesta),
        patch("grafo_0.nodos.revisar_comprension.ws_manager", mock_ws),
        patch("grafo_0.nodos.revisar_comprension.build_evento", return_value=MagicMock()),
    ):
        result = await revisar_comprension(estado)

    assert result == {"comprension_aprobada": False}
    mock_ws.broadcast.assert_awaited_once()
