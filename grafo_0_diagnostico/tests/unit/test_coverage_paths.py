"""Tests adicionales para cubrir rutas de error que aumentan la cobertura al 80%.

T061: pytest --cov=grafo_0 --cov-fail-under=80

Cubre:
- nodos/leer_adrs.py líneas 40,42,43  — degradación graceful cuando MCP falla
- herramientas/mcp_adr.py línea 53   — call_tool retorna lista directamente
- herramientas/mcp_interrupt.py       — happy paths de leer_interrupt_activo y marcar_procesado
- herramientas/mcp_contexto.py        — happy path directo (bypassing retry)
- herramientas/mcp_sesion.py          — rutas de error via __wrapped__
"""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from grafo_0.estado import estado_inicial


async def test_leer_adrs_nodo_degradacion_graceful() -> None:
    """Cuando _leer_adrs raises, el nodo retorna adrs_contexto=[] sin propagar.

    Cubre nodos/leer_adrs.py:40,42,43 (except-handler + log + fallback).
    """
    from grafo_0.nodos.leer_adrs import leer_adrs

    estado = estado_inicial("test-feature-id")
    estado["proyecto_id"] = "test-proyecto-id"

    with patch(
        "grafo_0.nodos.leer_adrs._leer_adrs",
        new=AsyncMock(side_effect=RuntimeError("MCP no disponible")),
    ):
        result = await leer_adrs(estado)

    assert result == {"adrs_contexto": []}


async def test_mcp_adr_retorna_lista_directa() -> None:
    """Cuando call_tool retorna una lista, mcp_adr.leer_adrs la retorna directamente.

    Cubre herramientas/mcp_adr.py:53 (rama isinstance(result, list)).
    """
    from grafo_0.herramientas.mcp_adr import leer_adrs as _leer_adrs_tool

    mock_adrs = [{"adr_id": "1", "titulo": "ADR Global 1"}]

    with patch(
        "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
        new_callable=AsyncMock,
        return_value=mock_adrs,
    ):
        result = await _leer_adrs_tool("test-proyecto-id")

    assert result == mock_adrs


async def test_mcp_interrupt_leer_activo_encontrado() -> None:
    """leer_interrupt_activo retorna el interrupt cuando existe uno activo.

    Cubre herramientas/mcp_interrupt.py happy path con resultado truthy.
    """
    from grafo_0.herramientas.mcp_interrupt import leer_interrupt_activo

    mock_interrupt = {"interrupt_id": "abc-123", "tipo": "DIAGNOSTICO_REVISION", "estado": "ESPERANDO_RESPUESTA"}

    with patch(
        "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
        new_callable=AsyncMock,
        return_value=mock_interrupt,
    ):
        result = await leer_interrupt_activo("test-feature-id")

    assert result == mock_interrupt


async def test_mcp_interrupt_leer_activo_ninguno() -> None:
    """leer_interrupt_activo retorna None cuando no hay interrupt activo.

    Cubre herramientas/mcp_interrupt.py rama None (log.debug).
    """
    from grafo_0.herramientas.mcp_interrupt import leer_interrupt_activo

    with patch(
        "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
        new_callable=AsyncMock,
        return_value=None,
    ):
        result = await leer_interrupt_activo("test-feature-id")

    assert result is None


async def test_mcp_interrupt_marcar_procesado_exitoso() -> None:
    """marcar_procesado retorna True cuando el interrupt se marca correctamente.

    Cubre herramientas/mcp_interrupt.py happy path de marcar_procesado.
    marcar_procesado delega a cliente_interno.marcar_interrupt_procesado via lazy import.
    """
    from grafo_0.herramientas.mcp_interrupt import marcar_procesado

    with patch(
        "grafo_0.servicios.cliente_interno.marcar_interrupt_procesado",
        new_callable=AsyncMock,
        return_value=True,
    ):
        result = await marcar_procesado("interrupt-id-xyz")

    assert result is True


async def test_mcp_interrupt_marcar_procesado_duplicado() -> None:
    """marcar_procesado retorna False cuando el interrupt ya fue respondido (duplicado).

    Cubre herramientas/mcp_interrupt.py rama exitoso=False.
    marcar_procesado delega a cliente_interno.marcar_interrupt_procesado via lazy import.
    """
    from grafo_0.herramientas.mcp_interrupt import marcar_procesado

    with patch(
        "grafo_0.servicios.cliente_interno.marcar_interrupt_procesado",
        new_callable=AsyncMock,
        return_value=False,
    ):
        result = await marcar_procesado("interrupt-id-xyz")

    assert result is False


async def test_mcp_contexto_error_path_via_wrapped() -> None:
    """leer_contexto_sesion exception handler se ejecuta cuando call_tool falla.

    Cubre herramientas/mcp_contexto.py exception path (líneas 40-43) via __wrapped__.
    """
    from grafo_0.herramientas.mcp_contexto import leer_contexto_sesion

    with patch(
        "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
        new_callable=AsyncMock,
        side_effect=RuntimeError("MCP caído"),
    ), pytest.raises(RuntimeError, match="MCP caído"):
        # __wrapped__ bypasses the tenacity retry decorator (no waits)
        await leer_contexto_sesion.__wrapped__("test-feature-id")  # type: ignore[attr-defined]


async def test_mcp_sesion_se_diag_error_path_via_wrapped() -> None:
    """upsert_se_diag exception handler se ejecuta cuando call_tool falla.

    Cubre herramientas/mcp_sesion.py exception path upsert_se_diag.
    """
    from grafo_0.herramientas.mcp_sesion import upsert_se_diag

    with patch(
        "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
        new_callable=AsyncMock,
        side_effect=RuntimeError("MCP caído"),
    ), pytest.raises(RuntimeError, match="MCP caído"):
        await upsert_se_diag.__wrapped__("test-feature-id", {"data": "x"})  # type: ignore[attr-defined]


async def test_mcp_sesion_se_comp_error_path_via_wrapped() -> None:
    """upsert_se_comp exception handler se ejecuta cuando call_tool falla.

    Cubre herramientas/mcp_sesion.py exception path upsert_se_comp.
    """
    from grafo_0.herramientas.mcp_sesion import upsert_se_comp

    with patch(
        "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
        new_callable=AsyncMock,
        side_effect=RuntimeError("MCP caído"),
    ), pytest.raises(RuntimeError, match="MCP caído"):
        await upsert_se_comp.__wrapped__("test-feature-id", {"data": "x"})  # type: ignore[attr-defined]
