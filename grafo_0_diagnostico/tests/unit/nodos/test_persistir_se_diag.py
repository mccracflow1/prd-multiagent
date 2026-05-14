"""Unit tests for grafo_0.nodos.persistir_se_diag."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from grafo_0.nodos.persistir_se_diag import persistir_se_diag


@pytest.mark.asyncio
async def test_persistir_se_diag_first_time_emits_diagnostico_listo():
    estado = {
        "feature_id": "feat-1",
        "se_diag": {"feature_id": "feat-1", "resumen": "ok"},
        # No interrupt_id_diag → primera vez
    }

    mock_evento = MagicMock()

    with (
        patch("grafo_0.nodos.persistir_se_diag.upsert_se_diag", new=AsyncMock()),
        patch("grafo_0.nodos.persistir_se_diag.crear_interrupt", new=AsyncMock(return_value="int-new")),
        patch("grafo_0.nodos.persistir_se_diag.build_evento", return_value=mock_evento) as mock_build,
        patch("grafo_0.nodos.persistir_se_diag.ws_manager") as mock_ws,
    ):
        mock_ws.broadcast = AsyncMock()
        result = await persistir_se_diag(estado)

    assert result == {"interrupt_id_diag": "int-new"}
    # Verify DIAGNOSTICO_LISTO (not ACTUALIZADO) was used
    args = mock_build.call_args
    from grafo_0.transporte.evento_ws import TipoEventoWS
    assert args.kwargs["tipo"] == TipoEventoWS.DIAGNOSTICO_LISTO
    mock_ws.broadcast.assert_awaited_once()


@pytest.mark.asyncio
async def test_persistir_se_diag_actualizacion_emits_diagnostico_actualizado():
    estado = {
        "feature_id": "feat-1",
        "se_diag": {"feature_id": "feat-1"},
        "interrupt_id_diag": "old-interrupt",  # already exists → actualizacion
    }

    mock_evento = MagicMock()

    with (
        patch("grafo_0.nodos.persistir_se_diag.upsert_se_diag", new=AsyncMock()),
        patch("grafo_0.nodos.persistir_se_diag.crear_interrupt", new=AsyncMock(return_value="int-new-2")),
        patch("grafo_0.nodos.persistir_se_diag.build_evento", return_value=mock_evento) as mock_build,
        patch("grafo_0.nodos.persistir_se_diag.ws_manager") as mock_ws,
    ):
        mock_ws.broadcast = AsyncMock()
        result = await persistir_se_diag(estado)

    assert result == {"interrupt_id_diag": "int-new-2"}
    from grafo_0.transporte.evento_ws import TipoEventoWS
    assert mock_build.call_args.kwargs["tipo"] == TipoEventoWS.DIAGNOSTICO_ACTUALIZADO


@pytest.mark.asyncio
async def test_persistir_se_diag_calls_upsert_with_se_diag():
    se_diag_data = {"feature_id": "feat-1", "resumen": "data"}
    estado = {"feature_id": "feat-1", "se_diag": se_diag_data}

    mock_upsert = AsyncMock()

    with (
        patch("grafo_0.nodos.persistir_se_diag.upsert_se_diag", mock_upsert),
        patch("grafo_0.nodos.persistir_se_diag.crear_interrupt", new=AsyncMock(return_value="int-x")),
        patch("grafo_0.nodos.persistir_se_diag.build_evento", return_value=MagicMock()),
        patch("grafo_0.nodos.persistir_se_diag.ws_manager") as mock_ws,
    ):
        mock_ws.broadcast = AsyncMock()
        await persistir_se_diag(estado)

    mock_upsert.assert_awaited_once_with("feat-1", se_diag_data)
