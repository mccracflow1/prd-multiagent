"""Unit tests for backend.mcp_server.tools.contexto."""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.models.domain import TipoArtefacto


def _make_session_ctx(db_mock):
    @asynccontextmanager
    async def _ctx():
        yield db_mock
    return _ctx


def _artefacto(grafo_id="GRAFO_0", tipo=TipoArtefacto.CONTEXTO_SESION, version=1):
    obj = MagicMock()
    obj.id = uuid.uuid4()
    obj.grafo_id = grafo_id
    obj.tipo_artefacto = tipo
    obj.version = version
    return obj


# ─── contexto_upsert ─────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_contexto_upsert_acl_error_unknown_grafo(mocker):
    from backend.mcp_server.tools.contexto import contexto_upsert
    with pytest.raises(ValueError):
        await contexto_upsert(
            grafo_id="GRAFO_X",
            feature_id=str(uuid.uuid4()),
            contenido={"key": "val"},
        )


@pytest.mark.asyncio
async def test_contexto_upsert_success(mocker):
    from backend.mcp_server.tools.contexto import contexto_upsert

    db = AsyncMock()
    art = _artefacto()
    mocker.patch("backend.mcp_server.tools.contexto.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.contexto.artefacto_service.upsert", new=AsyncMock(return_value=art))
    mocker.patch("backend.mcp_server.tools.contexto._ser", return_value={"id": str(art.id)})

    result = await contexto_upsert(
        grafo_id="GRAFO_0",
        feature_id=str(uuid.uuid4()),
        contenido={"rondaActual": 1},
    )
    assert result["id"] == str(art.id)


@pytest.mark.parametrize("grafo_id", ["GRAFO_0", "GRAFO_1", "GRAFO_2", "GRAFO_3", "GRAFO_4"])
@pytest.mark.asyncio
async def test_contexto_upsert_all_grafos_allowed(grafo_id, mocker):
    from backend.mcp_server.tools.contexto import contexto_upsert

    db = AsyncMock()
    art = _artefacto(grafo_id=grafo_id)
    mocker.patch("backend.mcp_server.tools.contexto.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.contexto.artefacto_service.upsert", new=AsyncMock(return_value=art))
    mocker.patch("backend.mcp_server.tools.contexto._ser", return_value={"id": str(art.id)})

    # Should not raise
    await contexto_upsert(grafo_id=grafo_id, feature_id=str(uuid.uuid4()), contenido={})


# ─── contexto_leer ───────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_contexto_leer_returns_none_when_no_match(mocker):
    from backend.mcp_server.tools.contexto import contexto_leer

    db = AsyncMock()
    # Return artefacto that belongs to different grafo
    art = _artefacto(grafo_id="GRAFO_1", tipo=TipoArtefacto.CONTEXTO_SESION)
    mocker.patch("backend.mcp_server.tools.contexto.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.contexto.artefacto_service.listar_por_feature", new=AsyncMock(return_value=[art]))

    result = await contexto_leer(feature_id=str(uuid.uuid4()), grafo_id="GRAFO_0")
    assert result is None


@pytest.mark.asyncio
async def test_contexto_leer_returns_highest_version(mocker):
    from backend.mcp_server.tools.contexto import contexto_leer

    db = AsyncMock()
    art_v1 = _artefacto(grafo_id="GRAFO_0", tipo=TipoArtefacto.CONTEXTO_SESION, version=1)
    art_v3 = _artefacto(grafo_id="GRAFO_0", tipo=TipoArtefacto.CONTEXTO_SESION, version=3)
    art_v2 = _artefacto(grafo_id="GRAFO_0", tipo=TipoArtefacto.CONTEXTO_SESION, version=2)
    mocker.patch("backend.mcp_server.tools.contexto.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.contexto.artefacto_service.listar_por_feature", new=AsyncMock(return_value=[art_v1, art_v3, art_v2]))
    mocker.patch("backend.mcp_server.tools.contexto._ser", side_effect=lambda x: {"id": str(x.id), "version": x.version})

    result = await contexto_leer(feature_id=str(uuid.uuid4()), grafo_id="GRAFO_0")
    assert result["version"] == 3


@pytest.mark.asyncio
async def test_contexto_leer_filters_by_tipo_artefacto(mocker):
    from backend.mcp_server.tools.contexto import contexto_leer

    db = AsyncMock()
    # Wrong tipo
    art_wrong = _artefacto(grafo_id="GRAFO_0", tipo=TipoArtefacto.SE_DIAG, version=5)
    mocker.patch("backend.mcp_server.tools.contexto.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.contexto.artefacto_service.listar_por_feature", new=AsyncMock(return_value=[art_wrong]))

    result = await contexto_leer(feature_id=str(uuid.uuid4()), grafo_id="GRAFO_0")
    assert result is None
