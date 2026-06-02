"""Unit tests for backend.mcp_server.tools.diagnostico."""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest


def _make_session_ctx(db_mock):
    @asynccontextmanager
    async def _ctx():
        yield db_mock
    return _ctx


def _art_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    return obj


# ─── diagnostico_escribir ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_diagnostico_escribir_calls_upsert_with_grafo0(mocker):
    from backend.mcp_server.tools.diagnostico import diagnostico_escribir

    db = AsyncMock()
    art = _art_obj()
    upsert = mocker.patch("backend.mcp_server.tools.diagnostico.artefacto_service.upsert", new=AsyncMock(return_value=art))
    mocker.patch("backend.mcp_server.tools.diagnostico.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.diagnostico._ser", return_value={"id": str(art.id)})

    fid = str(uuid.uuid4())
    result = await diagnostico_escribir(feature_id=fid, contenido={"vaciosDetectados": []})

    upsert.assert_awaited_once()
    call_kwargs = upsert.call_args.kwargs
    assert call_kwargs["grafo_id"] == "GRAFO_0"
    assert result["id"] == str(art.id)


@pytest.mark.asyncio
async def test_diagnostico_escribir_uses_se_diag_tipo(mocker):
    from backend.mcp_server.tools.diagnostico import diagnostico_escribir
    from backend.models.domain import TipoArtefacto

    db = AsyncMock()
    art = _art_obj()
    upsert = mocker.patch("backend.mcp_server.tools.diagnostico.artefacto_service.upsert", new=AsyncMock(return_value=art))
    mocker.patch("backend.mcp_server.tools.diagnostico.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.diagnostico._ser", return_value={})

    await diagnostico_escribir(feature_id=str(uuid.uuid4()), contenido={})
    assert upsert.call_args.kwargs["tipo_artefacto"] == TipoArtefacto.SE_DIAG


# ─── comprension_escribir ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_comprension_escribir_calls_upsert_with_grafo0(mocker):
    from backend.mcp_server.tools.diagnostico import comprension_escribir

    db = AsyncMock()
    art = _art_obj()
    upsert = mocker.patch("backend.mcp_server.tools.diagnostico.artefacto_service.upsert", new=AsyncMock(return_value=art))
    mocker.patch("backend.mcp_server.tools.diagnostico.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.diagnostico._ser", return_value={"id": str(art.id)})

    result = await comprension_escribir(feature_id=str(uuid.uuid4()), contenido={"alcance": "full"})
    assert upsert.call_args.kwargs["grafo_id"] == "GRAFO_0"
    assert result["id"] == str(art.id)


@pytest.mark.asyncio
async def test_comprension_escribir_uses_se_comp_tipo(mocker):
    from backend.mcp_server.tools.diagnostico import comprension_escribir
    from backend.models.domain import TipoArtefacto

    db = AsyncMock()
    art = _art_obj()
    upsert = mocker.patch("backend.mcp_server.tools.diagnostico.artefacto_service.upsert", new=AsyncMock(return_value=art))
    mocker.patch("backend.mcp_server.tools.diagnostico.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.diagnostico._ser", return_value={})

    await comprension_escribir(feature_id=str(uuid.uuid4()), contenido={})
    assert upsert.call_args.kwargs["tipo_artefacto"] == TipoArtefacto.SE_COMP


# ─── diagnostico_leer ────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_diagnostico_leer_returns_none_when_not_found(mocker):
    from backend.mcp_server.tools.diagnostico import diagnostico_leer

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.diagnostico.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.diagnostico.artefacto_service.get_ultimo_por_tipo", new=AsyncMock(return_value=None))
    mocker.patch("backend.mcp_server.tools.diagnostico._ser", return_value=None)

    result = await diagnostico_leer(feature_id=str(uuid.uuid4()))
    assert result is None


@pytest.mark.asyncio
async def test_diagnostico_leer_returns_serialized(mocker):
    from backend.mcp_server.tools.diagnostico import diagnostico_leer

    db = AsyncMock()
    art = _art_obj()
    mocker.patch("backend.mcp_server.tools.diagnostico.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.diagnostico.artefacto_service.get_ultimo_por_tipo", new=AsyncMock(return_value=art))
    mocker.patch("backend.mcp_server.tools.diagnostico._ser", return_value={"id": str(art.id)})

    result = await diagnostico_leer(feature_id=str(uuid.uuid4()))
    assert result["id"] == str(art.id)


# ─── comprension_leer ────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_comprension_leer_returns_none_when_not_found(mocker):
    from backend.mcp_server.tools.diagnostico import comprension_leer

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.diagnostico.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.diagnostico.artefacto_service.get_ultimo_por_tipo", new=AsyncMock(return_value=None))
    mocker.patch("backend.mcp_server.tools.diagnostico._ser", return_value=None)

    result = await comprension_leer(feature_id=str(uuid.uuid4()))
    assert result is None


@pytest.mark.asyncio
async def test_comprension_leer_returns_serialized(mocker):
    from backend.mcp_server.tools.diagnostico import comprension_leer
    from backend.models.domain import TipoArtefacto

    db = AsyncMock()
    art = _art_obj()
    svc = mocker.patch("backend.mcp_server.tools.diagnostico.artefacto_service.get_ultimo_por_tipo", new=AsyncMock(return_value=art))
    mocker.patch("backend.mcp_server.tools.diagnostico.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.diagnostico._ser", return_value={"id": str(art.id)})

    result = await comprension_leer(feature_id=str(uuid.uuid4()))
    assert result["id"] == str(art.id)
    assert svc.call_args.kwargs["tipo"] == TipoArtefacto.SE_COMP
