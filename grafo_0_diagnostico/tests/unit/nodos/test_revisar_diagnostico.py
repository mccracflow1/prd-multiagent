"""Unit tests for grafo_0.nodos.revisar_diagnostico."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_0.nodos.revisar_diagnostico import revisar_diagnostico, routing_revisar_diagnostico


# ---------------------------------------------------------------------------
# routing_revisar_diagnostico (pure function — no mocks needed)
# ---------------------------------------------------------------------------

def test_routing_confirmado_returns_elaborar_comprension():
    estado = {"feature_id": "feat-1", "diagnostico_confirmado": True}
    assert routing_revisar_diagnostico(estado) == "elaborar_comprension"


def test_routing_abandono_returns_terminar():
    estado = {"feature_id": "feat-1", "diagnostico_confirmado": False, "fase_actual": "TERMINADO_SIN_ARTEFACTOS"}
    assert routing_revisar_diagnostico(estado) == "terminar_sin_artefactos"


def test_routing_correccion_returns_aplicar_corr_diag():
    estado = {"feature_id": "feat-1", "diagnostico_confirmado": False, "fase_actual": "FASE_0"}
    assert routing_revisar_diagnostico(estado) == "aplicar_corr_diag"


# ---------------------------------------------------------------------------
# revisar_diagnostico node
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_revisar_diagnostico_confirmacion():
    estado = {"feature_id": "feat-1", "interrupt_id_diag": "int-1"}
    respuesta = {"tipo": "CONFIRMACION", "payload": {}}

    with patch("grafo_0.nodos.revisar_diagnostico.interrupt", return_value=respuesta):
        result = await revisar_diagnostico(estado)

    assert result == {"diagnostico_confirmado": True}


@pytest.mark.asyncio
async def test_revisar_diagnostico_abandono():
    estado = {"feature_id": "feat-1", "interrupt_id_diag": "int-1"}
    respuesta = {"tipo": "ABANDONO", "payload": {}}

    with patch("grafo_0.nodos.revisar_diagnostico.interrupt", return_value=respuesta):
        result = await revisar_diagnostico(estado)

    assert result["fase_actual"] == "TERMINADO_SIN_ARTEFACTOS"
    assert result["diagnostico_confirmado"] is False


@pytest.mark.asyncio
async def test_revisar_diagnostico_correccion():
    estado = {"feature_id": "feat-1", "interrupt_id_diag": "int-1"}
    respuesta = {"tipo": "CORRECCION", "payload": {"correcciones": "Acortar el alcance"}}

    with patch("grafo_0.nodos.revisar_diagnostico.interrupt", return_value=respuesta):
        result = await revisar_diagnostico(estado)

    assert result["correcciones_diag"] == "Acortar el alcance"
    assert result["diagnostico_confirmado"] is False


@pytest.mark.asyncio
async def test_revisar_diagnostico_correccion_con_titulo_desc():
    estado = {"feature_id": "feat-1", "interrupt_id_diag": "int-1"}
    respuesta = {
        "tipo": "CORRECCION",
        "payload": {
            "correcciones": "Ajustar",
            "titulo_idea": "Nuevo título",
            "descripcion_idea": "Nueva descripción",
        },
    }

    with patch("grafo_0.nodos.revisar_diagnostico.interrupt", return_value=respuesta):
        result = await revisar_diagnostico(estado)

    assert result["titulo_idea_actualizado"] == "Nuevo título"
    assert result["descripcion_idea_actualizada"] == "Nueva descripción"


@pytest.mark.asyncio
async def test_revisar_diagnostico_tipo_no_reconocido_emits_recordatorio():
    estado = {"feature_id": "feat-1", "interrupt_id_diag": "int-1"}
    respuesta = {"tipo": "TIPO_DESCONOCIDO", "payload": {}}

    mock_ws = MagicMock()
    mock_ws.broadcast = AsyncMock()

    with (
        patch("grafo_0.nodos.revisar_diagnostico.interrupt", return_value=respuesta),
        patch("grafo_0.nodos.revisar_diagnostico.ws_manager", mock_ws),
        patch("grafo_0.nodos.revisar_diagnostico.build_evento", return_value=MagicMock()),
    ):
        result = await revisar_diagnostico(estado)

    assert result == {"diagnostico_confirmado": False}
    mock_ws.broadcast.assert_awaited_once()
