"""Unit tests for backend.mcp_server.tools.adr."""
from __future__ import annotations

import types
import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# ─── helpers ─────────────────────────────────────────────────────────────────

def _make_session_ctx(db_mock):
    """Return an async context-manager that yields db_mock."""
    @asynccontextmanager
    async def _ctx():
        yield db_mock
    return _ctx


def _adr_obj(adr_id=None):
    """Return a simple namespace that behaves truthily and exposes needed attrs."""
    _id = adr_id or uuid.uuid4()
    return types.SimpleNamespace(
        id=_id,
        titulo="Test ADR",
        estado=types.SimpleNamespace(value="BORRADOR"),
    )


# ─── adr_consulta_inicial ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_adr_consulta_inicial_empty_proyecto_returns_empty():
    from backend.mcp_server.tools.adr import adr_consulta_inicial
    result = await adr_consulta_inicial(proyecto_id="  ")
    assert result == []


@pytest.mark.asyncio
async def test_adr_consulta_inicial_returns_serialized(mocker):
    from backend.mcp_server.tools.adr import adr_consulta_inicial

    db = AsyncMock()
    adr = _adr_obj()
    mocker.patch("backend.mcp_server.tools.adr.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.adr.adr_service.consulta_inicial_grafo", new=AsyncMock(return_value=[adr]))
    mocker.patch("backend.mcp_server.tools.adr._ser", return_value=[{"id": str(adr.id)}])

    result = await adr_consulta_inicial(proyecto_id=str(uuid.uuid4()))
    assert isinstance(result, list)


@pytest.mark.asyncio
async def test_adr_consulta_inicial_with_feature_id(mocker):
    from backend.mcp_server.tools.adr import adr_consulta_inicial

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.adr.get_session", return_value=_make_session_ctx(db)())
    mock_svc = mocker.patch("backend.mcp_server.tools.adr.adr_service.consulta_inicial_grafo", new=AsyncMock(return_value=[]))
    mocker.patch("backend.mcp_server.tools.adr._ser", return_value=[])

    fid = str(uuid.uuid4())
    pid = str(uuid.uuid4())
    await adr_consulta_inicial(proyecto_id=pid, feature_id=fid)
    mock_svc.assert_awaited_once()
    call_kwargs = mock_svc.call_args.kwargs
    assert call_kwargs["feature_id"] == uuid.UUID(fid)


# ─── adr_consulta_por_capa ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_adr_consulta_por_capa_empty_proyecto_returns_empty():
    from backend.mcp_server.tools.adr import adr_consulta_por_capa
    result = await adr_consulta_por_capa(proyecto_id="", capas=["BACKEND"])
    assert result == []


@pytest.mark.asyncio
async def test_adr_consulta_por_capa_calls_service(mocker):
    from backend.mcp_server.tools.adr import adr_consulta_por_capa

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.adr.get_session", return_value=_make_session_ctx(db)())
    mock_svc = mocker.patch("backend.mcp_server.tools.adr.adr_service.consulta_por_capa", new=AsyncMock(return_value=[]))
    mocker.patch("backend.mcp_server.tools.adr._ser", return_value=[])

    pid = str(uuid.uuid4())
    await adr_consulta_por_capa(proyecto_id=pid, capas=["BACKEND", "FRONTEND"])
    mock_svc.assert_awaited_once()


# ─── adr_crear ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_adr_crear_acl_error_grafo0(mocker):
    from backend.mcp_server.tools.adr import adr_crear
    pid = str(uuid.uuid4())
    with pytest.raises(ValueError):
        await adr_crear(
            grafo_id="GRAFO_0", titulo="T", contexto="C",
            decision_elegida="D", consecuencias="X",
            tipo_adr="FORMAL", alcance="GLOBAL", capa="BACKEND",
            subagente="sub", proyecto_id=pid,
        )


@pytest.mark.asyncio
async def test_adr_crear_formal_requires_min_2_alternativas(mocker):
    from backend.mcp_server.tools.adr import adr_crear
    pid = str(uuid.uuid4())
    with pytest.raises(ValueError, match="mínimo 2"):
        await adr_crear(
            grafo_id="GRAFO_2", titulo="T", contexto="C",
            decision_elegida="D", consecuencias="X",
            tipo_adr="FORMAL", alcance="GLOBAL", capa="BACKEND",
            subagente="sub", proyecto_id=pid,
            alternativas=[{"titulo": "only one"}],
        )


@pytest.mark.asyncio
async def test_adr_crear_formal_no_alternativas_raises(mocker):
    from backend.mcp_server.tools.adr import adr_crear
    pid = str(uuid.uuid4())
    with pytest.raises(ValueError, match="mínimo 2"):
        await adr_crear(
            grafo_id="GRAFO_2", titulo="T", contexto="C",
            decision_elegida="D", consecuencias="X",
            tipo_adr="FORMAL", alcance="GLOBAL", capa="BACKEND",
            subagente="sub", proyecto_id=pid,
        )


@pytest.mark.asyncio
async def test_adr_crear_success(mocker):
    from backend.mcp_server.tools.adr import adr_crear

    db = AsyncMock()
    adr = _adr_obj()
    mocker.patch("backend.mcp_server.tools.adr.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.adr.adr_service.upsert", new=AsyncMock(return_value=adr))
    mocker.patch("backend.mcp_server.tools.adr._ser", return_value={"id": str(adr.id)})

    pid = str(uuid.uuid4())
    result = await adr_crear(
        grafo_id="GRAFO_2", titulo="T", contexto="C",
        decision_elegida="D", consecuencias="X",
        tipo_adr="DECISION_IMPLEMENTACION", alcance="GLOBAL", capa="BACKEND",
        subagente="sub", proyecto_id=pid,
    )
    assert result["id"] == str(adr.id)


@pytest.mark.asyncio
async def test_adr_crear_formal_with_2_alternativas_success(mocker):
    from backend.mcp_server.tools.adr import adr_crear

    db = AsyncMock()
    adr = _adr_obj()
    mocker.patch("backend.mcp_server.tools.adr.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.adr.adr_service.upsert", new=AsyncMock(return_value=adr))
    mocker.patch("backend.mcp_server.tools.adr._ser", return_value={"id": str(adr.id)})

    pid = str(uuid.uuid4())
    result = await adr_crear(
        grafo_id="GRAFO_2", titulo="T", contexto="C",
        decision_elegida="D", consecuencias="X",
        tipo_adr="FORMAL", alcance="GLOBAL", capa="BACKEND",
        subagente="sub", proyecto_id=pid,
        alternativas=[{"titulo": "A1"}, {"titulo": "A2"}],
    )
    assert result["id"] == str(adr.id)


# ─── adr_actualizar_estado ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_adr_actualizar_estado_only_grafo2():
    from backend.mcp_server.tools.adr import adr_actualizar_estado
    with pytest.raises(ValueError, match="GRAFO_2"):
        await adr_actualizar_estado(
            grafo_id="GRAFO_3",
            adr_id=str(uuid.uuid4()),
            nuevo_estado="APROBADO",
        )


@pytest.mark.asyncio
async def test_adr_actualizar_estado_not_found(mocker):
    from backend.mcp_server.tools.adr import adr_actualizar_estado

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.adr.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.adr.adr_service.update", new=AsyncMock(return_value=None))

    with pytest.raises(ValueError, match="no encontrado"):
        await adr_actualizar_estado(
            grafo_id="GRAFO_2",
            adr_id=str(uuid.uuid4()),
            nuevo_estado="APROBADO",
        )


@pytest.mark.asyncio
async def test_adr_actualizar_estado_success(mocker):
    from backend.mcp_server.tools.adr import adr_actualizar_estado

    db = AsyncMock()
    adr = _adr_obj()
    mocker.patch("backend.mcp_server.tools.adr.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.adr.adr_service.update", new=AsyncMock(return_value=adr))
    mocker.patch("backend.mcp_server.tools.adr._ser", return_value={"id": str(adr.id)})

    result = await adr_actualizar_estado(
        grafo_id="GRAFO_2",
        adr_id=str(uuid.uuid4()),
        nuevo_estado="APROBADO",
    )
    assert result["id"] == str(adr.id)


# ─── adr_leer ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_adr_leer_returns_none_when_not_found(mocker):
    from backend.mcp_server.tools.adr import adr_leer

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.adr.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.adr.adr_service.get", new=AsyncMock(return_value=None))
    mocker.patch("backend.mcp_server.tools.adr._ser", return_value=None)

    result = await adr_leer(adr_id=str(uuid.uuid4()))
    assert result is None


@pytest.mark.asyncio
async def test_adr_leer_returns_serialized(mocker):
    from backend.mcp_server.tools.adr import adr_leer

    db = AsyncMock()
    adr = _adr_obj()
    mocker.patch("backend.mcp_server.tools.adr.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.adr.adr_service.get", new=AsyncMock(return_value=adr))
    mocker.patch("backend.mcp_server.tools.adr._ser", return_value={"id": str(adr.id)})

    result = await adr_leer(adr_id=str(uuid.uuid4()))
    assert result["id"] == str(adr.id)
