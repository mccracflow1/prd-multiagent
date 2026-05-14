"""Tests unitarios para grafo_0.nodos.persistir_se_comp."""
from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, patch

import pytest

from grafo_0.nodos.persistir_se_comp import persistir_se_comp

_FEATURE_ID = "550e8400-e29b-41d4-a716-446655440000"
_INTERRUPT_ID = "aabbccdd-1234-5678-9abc-def012345678"


def _estado(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "feature_id": _FEATURE_ID,
        "se_comp": {"tipo_artefacto": "SE_COMP", "version": 1},
        "interrupt_id_comp": None,
    }
    base.update(overrides)
    return base


@pytest.mark.asyncio
async def test_persistir_se_comp_primera_vez_emite_comprension_lista() -> None:
    with (
        patch("grafo_0.nodos.persistir_se_comp.upsert_se_comp", new_callable=AsyncMock) as mock_upsert,
        patch("grafo_0.nodos.persistir_se_comp.crear_interrupt", new_callable=AsyncMock, return_value=_INTERRUPT_ID) as mock_crear,
        patch("grafo_0.nodos.persistir_se_comp.ws_manager") as mock_ws,
    ):
        mock_ws.broadcast = AsyncMock()
        result = await persistir_se_comp(_estado())

    assert result == {"interrupt_id_comp": _INTERRUPT_ID}
    mock_upsert.assert_called_once_with(_FEATURE_ID, {"tipo_artefacto": "SE_COMP", "version": 1})
    mock_crear.assert_called_once()
    # Verificar que el tipo_interrupt es COMPRENSION_REVISION
    call_kwargs = mock_crear.call_args[1]
    assert call_kwargs["tipo"] == "COMPRENSION_REVISION"
    assert call_kwargs["payload"]["es_actualizacion"] is False
    mock_ws.broadcast.assert_called_once()


@pytest.mark.asyncio
async def test_persistir_se_comp_actualizacion_emite_comprension_actualizada() -> None:
    with (
        patch("grafo_0.nodos.persistir_se_comp.upsert_se_comp", new_callable=AsyncMock),
        patch("grafo_0.nodos.persistir_se_comp.crear_interrupt", new_callable=AsyncMock, return_value=_INTERRUPT_ID),
        patch("grafo_0.nodos.persistir_se_comp.ws_manager") as mock_ws,
        patch("grafo_0.nodos.persistir_se_comp.build_evento") as mock_build,
    ):
        mock_ws.broadcast = AsyncMock()
        mock_build.return_value = {"tipo": "COMPRENSION_ACTUALIZADA"}

        await persistir_se_comp(_estado(interrupt_id_comp="prev-interrupt-id"))

    # Verificar que se usó COMPRENSION_ACTUALIZADA
    from grafo_0.transporte.evento_ws import TipoEventoWS
    call_kwargs = mock_build.call_args[1]
    assert call_kwargs["tipo"] == TipoEventoWS.COMPRENSION_ACTUALIZADA


@pytest.mark.asyncio
async def test_persistir_se_comp_retorna_interrupt_id() -> None:
    with (
        patch("grafo_0.nodos.persistir_se_comp.upsert_se_comp", new_callable=AsyncMock),
        patch("grafo_0.nodos.persistir_se_comp.crear_interrupt", new_callable=AsyncMock, return_value="new-id"),
        patch("grafo_0.nodos.persistir_se_comp.ws_manager") as mock_ws,
    ):
        mock_ws.broadcast = AsyncMock()
        result = await persistir_se_comp(_estado())

    assert result["interrupt_id_comp"] == "new-id"
