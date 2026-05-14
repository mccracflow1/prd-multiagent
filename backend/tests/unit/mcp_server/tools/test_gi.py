"""Unit tests for backend.mcp_server.tools.gi."""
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


# ─── gi_leer ─────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_gi_leer_default_tipo_gi_final(mocker):
    from backend.mcp_server.tools.gi import gi_leer
    from backend.models.domain import TipoArtefacto

    db = AsyncMock()
    art = _art_obj()
    svc = mocker.patch("backend.mcp_server.tools.gi.artefacto_service.get_ultimo_por_tipo", new=AsyncMock(return_value=art))
    mocker.patch("backend.mcp_server.tools.gi.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.gi._ser", return_value={"id": str(art.id)})

    await gi_leer(feature_id=str(uuid.uuid4()))
    assert svc.call_args.kwargs["tipo"] == TipoArtefacto.GI_FINAL


@pytest.mark.asyncio
async def test_gi_leer_gi_borrador(mocker):
    from backend.mcp_server.tools.gi import gi_leer
    from backend.models.domain import TipoArtefacto

    db = AsyncMock()
    art = _art_obj()
    svc = mocker.patch("backend.mcp_server.tools.gi.artefacto_service.get_ultimo_por_tipo", new=AsyncMock(return_value=art))
    mocker.patch("backend.mcp_server.tools.gi.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.gi._ser", return_value={"id": str(art.id)})

    await gi_leer(feature_id=str(uuid.uuid4()), tipo="GI_BORRADOR")
    assert svc.call_args.kwargs["tipo"] == TipoArtefacto.GI_BORRADOR


@pytest.mark.asyncio
async def test_gi_leer_returns_none(mocker):
    from backend.mcp_server.tools.gi import gi_leer

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.gi.artefacto_service.get_ultimo_por_tipo", new=AsyncMock(return_value=None))
    mocker.patch("backend.mcp_server.tools.gi.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.gi._ser", return_value=None)

    result = await gi_leer(feature_id=str(uuid.uuid4()))
    assert result is None


# ─── gi_escribir ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_gi_escribir_acl_error(mocker):
    from backend.mcp_server.tools.gi import gi_escribir
    with pytest.raises(ValueError):
        await gi_escribir(
            grafo_id="GRAFO_0",
            feature_id=str(uuid.uuid4()),
            tipo="GI_BORRADOR",
            contenido={},
        )


@pytest.mark.asyncio
async def test_gi_escribir_grafo1_gi_borrador_success(mocker):
    from backend.mcp_server.tools.gi import gi_escribir

    db = AsyncMock()
    art = _art_obj()
    mocker.patch("backend.mcp_server.tools.gi.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.gi.artefacto_service.upsert", new=AsyncMock(return_value=art))
    mocker.patch("backend.mcp_server.tools.gi._ser", return_value={"id": str(art.id)})

    result = await gi_escribir(
        grafo_id="GRAFO_1",
        feature_id=str(uuid.uuid4()),
        tipo="GI_BORRADOR",
        contenido={"key": "val"},
    )
    assert result["id"] == str(art.id)


@pytest.mark.asyncio
async def test_gi_escribir_grafo2_gi_final_success(mocker):
    from backend.mcp_server.tools.gi import gi_escribir

    db = AsyncMock()
    art = _art_obj()
    mocker.patch("backend.mcp_server.tools.gi.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.gi.artefacto_service.upsert", new=AsyncMock(return_value=art))
    mocker.patch("backend.mcp_server.tools.gi._ser", return_value={"id": str(art.id)})

    result = await gi_escribir(
        grafo_id="GRAFO_2",
        feature_id=str(uuid.uuid4()),
        tipo="GI_FINAL",
        contenido={"descripcionFuncional": "..."},
    )
    assert result["id"] == str(art.id)


@pytest.mark.asyncio
async def test_gi_escribir_invalid_tipo_raises():
    from backend.mcp_server.tools.gi import gi_escribir
    with pytest.raises(ValueError):
        await gi_escribir(
            grafo_id="GRAFO_1",
            feature_id=str(uuid.uuid4()),
            tipo="TIPO_INVALIDO",
            contenido={},
        )
