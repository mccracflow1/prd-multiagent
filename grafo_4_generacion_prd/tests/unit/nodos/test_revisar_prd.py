"""Tests for grafo_4.nodos.revisar_prd."""
from __future__ import annotations

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _estado(extra: dict | None = None) -> dict:
    base = {
        "prd_id": "prd-rev-1",
        "interrupt_id_prd": "intr-abc",
    }
    if extra:
        base.update(extra)
    return base


# ---------------------------------------------------------------------------
# Tests: APROBADO
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_revisar_prd_aprobado(mocker):
    """interrupt returns APROBADO → lt_aprobo_prd=True, broadcast PRD_APROBADO."""
    respuesta = {"decision": "APROBADO", "comentarios": {}, "notas_reconstruir": None}
    mocker.patch("grafo_4.nodos.revisar_prd.interrupt", return_value=respuesta)
    mock_broadcast = mocker.patch(
        "grafo_4.nodos.revisar_prd.ws_manager.broadcast", return_value=None
    )
    mocker.patch("grafo_4.nodos.revisar_prd.ws_manager.broadcast", new=mocker.AsyncMock(return_value=None))

    from grafo_4.nodos.revisar_prd import revisar_prd
    result = await revisar_prd(_estado())

    assert result["lt_aprobo_prd"] is True
    assert result["lt_solicito_revision_puntual"] is False
    assert result["lt_solicito_reconstruir"] is False
    assert result["interrupt_id_prd"] is None
    assert result["workers_afectados"] == []


@pytest.mark.asyncio
async def test_revisar_prd_aprobado_broadcasts_ws(mocker):
    """APROBADO decision broadcasts PRD_APROBADO event."""
    respuesta = {"decision": "APROBADO"}
    mocker.patch("grafo_4.nodos.revisar_prd.interrupt", return_value=respuesta)
    mock_broadcast = mocker.AsyncMock(return_value=None)
    mocker.patch("grafo_4.nodos.revisar_prd.ws_manager.broadcast", mock_broadcast)

    from grafo_4.nodos.revisar_prd import revisar_prd
    from grafo_4.transporte.evento_ws import TipoEventoWS
    await revisar_prd(_estado())

    assert mock_broadcast.called
    call_args = mock_broadcast.call_args
    evento = call_args[0][1]
    assert evento.tipo_evento == TipoEventoWS.PRD_APROBADO


# ---------------------------------------------------------------------------
# Tests: REVISION_PUNTUAL
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_revisar_prd_revision_puntual_con_comentarios(mocker):
    """REVISION_PUNTUAL with matching sections → workers_afectados populated."""
    respuesta = {
        "decision": "REVISION_PUNTUAL",
        "comentarios": {"Alcance de Negocio": "Falta detalle", "Backend": "Revisar endpoints"},
        "notas_reconstruir": None,
    }
    mocker.patch("grafo_4.nodos.revisar_prd.interrupt", return_value=respuesta)
    mocker.patch("grafo_4.nodos.revisar_prd.ws_manager.broadcast", mocker.AsyncMock(return_value=None))

    from grafo_4.nodos.revisar_prd import revisar_prd
    result = await revisar_prd(_estado())

    assert result["lt_solicito_revision_puntual"] is True
    assert result["lt_aprobo_prd"] is False
    assert result["lt_solicito_reconstruir"] is False
    assert "SUB_ALCANCE_NEGOCIO" in result["workers_afectados"]
    assert "SUB_BACKEND" in result["workers_afectados"]


@pytest.mark.asyncio
async def test_revisar_prd_revision_puntual_sin_secciones_conocidas(mocker):
    """REVISION_PUNTUAL with unknown section names → workers_afectados empty."""
    respuesta = {
        "decision": "REVISION_PUNTUAL",
        "comentarios": {"SeccionInventada": "algo"},
        "notas_reconstruir": None,
    }
    mocker.patch("grafo_4.nodos.revisar_prd.interrupt", return_value=respuesta)
    mocker.patch("grafo_4.nodos.revisar_prd.ws_manager.broadcast", mocker.AsyncMock(return_value=None))

    from grafo_4.nodos.revisar_prd import revisar_prd
    result = await revisar_prd(_estado())

    assert result["workers_afectados"] == []


@pytest.mark.asyncio
async def test_revisar_prd_revision_puntual_broadcasts_ws(mocker):
    """REVISION_PUNTUAL broadcasts PRD_EN_REVISION_PUNTUAL event."""
    respuesta = {
        "decision": "REVISION_PUNTUAL",
        "comentarios": {"Backend": "x"},
    }
    mocker.patch("grafo_4.nodos.revisar_prd.interrupt", return_value=respuesta)
    mock_broadcast = mocker.AsyncMock(return_value=None)
    mocker.patch("grafo_4.nodos.revisar_prd.ws_manager.broadcast", mock_broadcast)

    from grafo_4.nodos.revisar_prd import revisar_prd
    from grafo_4.transporte.evento_ws import TipoEventoWS
    await revisar_prd(_estado())

    evento = mock_broadcast.call_args[0][1]
    assert evento.tipo_evento == TipoEventoWS.PRD_EN_REVISION_PUNTUAL


# ---------------------------------------------------------------------------
# Tests: RECONSTRUIR
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_revisar_prd_reconstruir(mocker):
    """RECONSTRUIR decision → lt_solicito_reconstruir=True."""
    respuesta = {
        "decision": "RECONSTRUIR",
        "comentarios": {},
        "notas_reconstruir": "Rehacer todo",
    }
    mocker.patch("grafo_4.nodos.revisar_prd.interrupt", return_value=respuesta)
    mocker.patch("grafo_4.nodos.revisar_prd.ws_manager.broadcast", mocker.AsyncMock(return_value=None))

    from grafo_4.nodos.revisar_prd import revisar_prd
    result = await revisar_prd(_estado())

    assert result["lt_solicito_reconstruir"] is True
    assert result["lt_aprobo_prd"] is False
    assert result["notas_reconstruir"] == "Rehacer todo"
    assert result["workers_afectados"] == []


@pytest.mark.asyncio
async def test_revisar_prd_reconstruir_broadcasts_ws(mocker):
    """RECONSTRUIR broadcasts PRD_RECONSTRUYENDO event."""
    respuesta = {"decision": "RECONSTRUIR", "notas_reconstruir": "nota"}
    mocker.patch("grafo_4.nodos.revisar_prd.interrupt", return_value=respuesta)
    mock_broadcast = mocker.AsyncMock(return_value=None)
    mocker.patch("grafo_4.nodos.revisar_prd.ws_manager.broadcast", mock_broadcast)

    from grafo_4.nodos.revisar_prd import revisar_prd
    from grafo_4.transporte.evento_ws import TipoEventoWS
    await revisar_prd(_estado())

    evento = mock_broadcast.call_args[0][1]
    assert evento.tipo_evento == TipoEventoWS.PRD_RECONSTRUYENDO


@pytest.mark.asyncio
async def test_revisar_prd_reconstruir_sin_notas(mocker):
    """RECONSTRUIR with no notas_reconstruir → event payload notas=''."""
    respuesta = {"decision": "RECONSTRUIR"}
    mocker.patch("grafo_4.nodos.revisar_prd.interrupt", return_value=respuesta)
    mock_broadcast = mocker.AsyncMock(return_value=None)
    mocker.patch("grafo_4.nodos.revisar_prd.ws_manager.broadcast", mock_broadcast)

    from grafo_4.nodos.revisar_prd import revisar_prd
    result = await revisar_prd(_estado())

    assert result["notas_reconstruir"] is None
    evento = mock_broadcast.call_args[0][1]
    assert evento.payload["notas"] == ""


# ---------------------------------------------------------------------------
# Tests: defaults and state cleanup
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_revisar_prd_default_decision_aprobado(mocker):
    """interrupt returns empty dict → defaults to APROBADO."""
    mocker.patch("grafo_4.nodos.revisar_prd.interrupt", return_value={})
    mocker.patch("grafo_4.nodos.revisar_prd.ws_manager.broadcast", mocker.AsyncMock(return_value=None))

    from grafo_4.nodos.revisar_prd import revisar_prd
    result = await revisar_prd(_estado())

    assert result["lt_aprobo_prd"] is True


@pytest.mark.asyncio
async def test_revisar_prd_clears_interrupt_id(mocker):
    """interrupt_id_prd is always cleared to None in the result."""
    mocker.patch("grafo_4.nodos.revisar_prd.interrupt", return_value={"decision": "APROBADO"})
    mocker.patch("grafo_4.nodos.revisar_prd.ws_manager.broadcast", mocker.AsyncMock(return_value=None))

    from grafo_4.nodos.revisar_prd import revisar_prd
    result = await revisar_prd(_estado({"interrupt_id_prd": "intr-xyz"}))

    assert result["interrupt_id_prd"] is None


@pytest.mark.asyncio
async def test_revisar_prd_comentarios_propagated(mocker):
    """comentarios_lt from interrupt response are returned in result."""
    comentarios = {"Frontend": "Falta responsive"}
    mocker.patch("grafo_4.nodos.revisar_prd.interrupt", return_value={
        "decision": "REVISION_PUNTUAL",
        "comentarios": comentarios,
    })
    mocker.patch("grafo_4.nodos.revisar_prd.ws_manager.broadcast", mocker.AsyncMock(return_value=None))

    from grafo_4.nodos.revisar_prd import revisar_prd
    result = await revisar_prd(_estado())

    assert result["comentarios_lt"] == comentarios
