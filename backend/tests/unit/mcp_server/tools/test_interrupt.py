"""Unit tests for backend.mcp_server.tools.interrupt."""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.database import DatabaseSessionError


def _make_session_ctx(db_mock):
    @asynccontextmanager
    async def _ctx():
        yield db_mock
    return _ctx


def _interrupt_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    return obj


# ─── interrupt_crear ─────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_interrupt_crear_unknown_grafo_raises():
    from backend.mcp_server.tools.interrupt import interrupt_crear
    with pytest.raises(ValueError, match="GRAFO_X"):
        await interrupt_crear(
            grafo_id="GRAFO_X",
            feature_id=str(uuid.uuid4()),
            tipo="TANDA_PREGUNTAS",
            thread_id=str(uuid.uuid4()),
            payload={},
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("grafo_id", ["GRAFO_0", "GRAFO_1", "GRAFO_2", "GRAFO_3", "GRAFO_4"])
async def test_interrupt_crear_all_grafos_success(grafo_id, mocker):
    from backend.mcp_server.tools.interrupt import interrupt_crear

    db = AsyncMock()
    interrupt = _interrupt_obj()
    mocker.patch("backend.mcp_server.tools.interrupt.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.interrupt.interrupt_service.create", new=AsyncMock(return_value=interrupt))
    mocker.patch("backend.mcp_server.tools.interrupt._ser", return_value={"id": str(interrupt.id)})

    result = await interrupt_crear(
        grafo_id=grafo_id,
        feature_id=str(uuid.uuid4()),
        tipo="TANDA_PREGUNTAS",
        thread_id=str(uuid.uuid4()),
        payload={"key": "val"},
    )
    assert result["id"] == str(interrupt.id)


@pytest.mark.asyncio
async def test_interrupt_crear_invalid_tipo_raises():
    from backend.mcp_server.tools.interrupt import interrupt_crear
    with pytest.raises((ValueError, DatabaseSessionError)):
        await interrupt_crear(
            grafo_id="GRAFO_0",
            feature_id=str(uuid.uuid4()),
            tipo="TIPO_INVALIDO",
            thread_id=str(uuid.uuid4()),
            payload={},
        )


# ─── interrupt_leer_activo ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_interrupt_leer_activo_none_when_both_none(mocker):
    from backend.mcp_server.tools.interrupt import interrupt_leer_activo

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.interrupt.get_session", return_value=_make_session_ctx(db)())

    result = await interrupt_leer_activo(feature_id=None, grafo_id=None, thread_id=None)
    assert result is None


@pytest.mark.asyncio
async def test_interrupt_leer_activo_by_thread_id(mocker):
    from backend.mcp_server.tools.interrupt import interrupt_leer_activo

    db = AsyncMock()
    interrupt = _interrupt_obj()
    svc = mocker.patch("backend.mcp_server.tools.interrupt.interrupt_service.get_activo_por_thread", new=AsyncMock(return_value=interrupt))
    mocker.patch("backend.mcp_server.tools.interrupt.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.interrupt._ser", return_value={"id": str(interrupt.id)})

    tid = str(uuid.uuid4())
    result = await interrupt_leer_activo(thread_id=tid)
    svc.assert_awaited_once()
    assert result["id"] == str(interrupt.id)


@pytest.mark.asyncio
async def test_interrupt_leer_activo_by_feature_id(mocker):
    from backend.mcp_server.tools.interrupt import interrupt_leer_activo

    db = AsyncMock()
    interrupt = _interrupt_obj()
    svc = mocker.patch("backend.mcp_server.tools.interrupt.interrupt_service.get_activo", new=AsyncMock(return_value=interrupt))
    mocker.patch("backend.mcp_server.tools.interrupt.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.interrupt._ser", return_value={"id": str(interrupt.id)})

    fid = str(uuid.uuid4())
    result = await interrupt_leer_activo(feature_id=fid)
    svc.assert_awaited_once()
    assert result["id"] == str(interrupt.id)


@pytest.mark.asyncio
async def test_interrupt_leer_activo_by_feature_id_with_grafo(mocker):
    from backend.mcp_server.tools.interrupt import interrupt_leer_activo

    db = AsyncMock()
    interrupt = _interrupt_obj()
    svc = mocker.patch("backend.mcp_server.tools.interrupt.interrupt_service.get_activo", new=AsyncMock(return_value=interrupt))
    mocker.patch("backend.mcp_server.tools.interrupt.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.interrupt._ser", return_value={"id": str(interrupt.id)})

    result = await interrupt_leer_activo(feature_id=str(uuid.uuid4()), grafo_id="GRAFO_1")
    call_kwargs = svc.call_args.kwargs
    assert call_kwargs["grafo_id"] == "GRAFO_1"
    assert result["id"] == str(interrupt.id)


@pytest.mark.asyncio
async def test_interrupt_leer_activo_returns_none_when_no_interrupt(mocker):
    from backend.mcp_server.tools.interrupt import interrupt_leer_activo

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.interrupt.interrupt_service.get_activo", new=AsyncMock(return_value=None))
    mocker.patch("backend.mcp_server.tools.interrupt.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.interrupt._ser", return_value=None)

    result = await interrupt_leer_activo(feature_id=str(uuid.uuid4()))
    assert result is None
