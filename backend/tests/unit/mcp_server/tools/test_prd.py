"""Unit tests for backend.mcp_server.tools.prd."""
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


def _prd_obj(pid=None):
    obj = MagicMock()
    obj.id = pid or uuid.uuid4()
    return obj


# ─── prd_leer ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_prd_leer_returns_list(mocker):
    from backend.mcp_server.tools.prd import prd_leer

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.listar_por_feature", new=AsyncMock(return_value=[]))
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value=[])

    result = await prd_leer(feature_id=str(uuid.uuid4()))
    assert result == []


# ─── prd_leer_por_feature ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_prd_leer_por_feature_returns_list(mocker):
    from backend.mcp_server.tools.prd import prd_leer_por_feature

    db = AsyncMock()
    p = _prd_obj()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.listar_por_feature", new=AsyncMock(return_value=[p]))
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value=[{"id": str(p.id)}])

    result = await prd_leer_por_feature(feature_id=str(uuid.uuid4()))
    assert len(result) == 1


# ─── prd_crear ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_prd_crear_success(mocker):
    from backend.mcp_server.tools.prd import prd_crear

    db = AsyncMock()
    p = _prd_obj()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.create", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd.prd_service.asociar_historias", new=AsyncMock())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.get", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value={"id": str(p.id)})

    hu_id = str(uuid.uuid4())
    result = await prd_crear(feature_id=str(uuid.uuid4()), hu_ids=[hu_id])
    assert result["id"] == str(p.id)


@pytest.mark.asyncio
async def test_prd_crear_with_custom_id(mocker):
    from backend.mcp_server.tools.prd import prd_crear

    db = AsyncMock()
    custom_id = uuid.uuid4()
    p = _prd_obj(pid=custom_id)
    create_svc = mocker.patch("backend.mcp_server.tools.prd.prd_service.create", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd.prd_service.asociar_historias", new=AsyncMock())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.get", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value={"id": str(p.id)})

    await prd_crear(feature_id=str(uuid.uuid4()), hu_ids=[], id=str(custom_id))
    obj_in = create_svc.call_args.kwargs["obj_in"]
    assert obj_in["id"] == custom_id


@pytest.mark.asyncio
async def test_prd_crear_empty_hu_ids_skips_asociar(mocker):
    from backend.mcp_server.tools.prd import prd_crear

    db = AsyncMock()
    p = _prd_obj()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.create", new=AsyncMock(return_value=p))
    asociar = mocker.patch("backend.mcp_server.tools.prd.prd_service.asociar_historias", new=AsyncMock())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.get", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value={"id": str(p.id)})

    await prd_crear(feature_id=str(uuid.uuid4()), hu_ids=[])
    asociar.assert_not_awaited()


# ─── prd_actualizar ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_prd_actualizar_not_found_raises(mocker):
    from backend.mcp_server.tools.prd import prd_actualizar

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.actualizar", new=AsyncMock(return_value=None))

    with pytest.raises(ValueError, match="no encontrado"):
        await prd_actualizar(prd_id=str(uuid.uuid4()), contenido_markdown="content")


@pytest.mark.asyncio
async def test_prd_actualizar_with_no_changes_calls_get(mocker):
    from backend.mcp_server.tools.prd import prd_actualizar

    db = AsyncMock()
    p = _prd_obj()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    get_svc = mocker.patch("backend.mcp_server.tools.prd.prd_service.get", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value={"id": str(p.id)})

    result = await prd_actualizar(prd_id=str(uuid.uuid4()))
    get_svc.assert_awaited_once()
    assert result["id"] == str(p.id)


@pytest.mark.asyncio
async def test_prd_actualizar_generando_alias(mocker):
    from backend.mcp_server.tools.prd import prd_actualizar
    from backend.models.domain import EstadoPRD

    db = AsyncMock()
    p = _prd_obj()
    actualizar = mocker.patch("backend.mcp_server.tools.prd.prd_service.actualizar", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value={"id": str(p.id)})

    await prd_actualizar(prd_id=str(uuid.uuid4()), estado="GENERANDO")
    obj_in = actualizar.call_args.kwargs["obj_in"]
    assert obj_in["estado"] == EstadoPRD.EN_CONSTRUCCION


@pytest.mark.asyncio
async def test_prd_actualizar_conflictos_json_parsed(mocker):
    from backend.mcp_server.tools.prd import prd_actualizar

    db = AsyncMock()
    p = _prd_obj()
    actualizar = mocker.patch("backend.mcp_server.tools.prd.prd_service.actualizar", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value={"id": str(p.id)})

    await prd_actualizar(prd_id=str(uuid.uuid4()), conflictos_json='{"key": "val"}')
    obj_in = actualizar.call_args.kwargs["obj_in"]
    assert obj_in["conflictos_detectados"] == {"key": "val"}


@pytest.mark.asyncio
async def test_prd_actualizar_conflictos_dict_takes_precedence(mocker):
    from backend.mcp_server.tools.prd import prd_actualizar

    db = AsyncMock()
    p = _prd_obj()
    actualizar = mocker.patch("backend.mcp_server.tools.prd.prd_service.actualizar", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value={"id": str(p.id)})

    await prd_actualizar(
        prd_id=str(uuid.uuid4()),
        conflictos_detectados={"from_dict": True},
        conflictos_json='{"from_json": true}',
    )
    obj_in = actualizar.call_args.kwargs["obj_in"]
    assert obj_in["conflictos_detectados"] == {"from_dict": True}


@pytest.mark.asyncio
async def test_prd_actualizar_invalid_json_skips_conflictos(mocker):
    from backend.mcp_server.tools.prd import prd_actualizar

    db = AsyncMock()
    p = _prd_obj()
    actualizar = mocker.patch("backend.mcp_server.tools.prd.prd_service.actualizar", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value={"id": str(p.id)})

    # Bad JSON - should not raise, conflictos silently skipped
    await prd_actualizar(
        prd_id=str(uuid.uuid4()),
        contenido_markdown="content",
        conflictos_json="not-valid-json",
    )
    obj_in = actualizar.call_args.kwargs["obj_in"]
    assert "conflictos_detectados" not in obj_in


@pytest.mark.asyncio
async def test_prd_actualizar_unknown_estado_ignored(mocker):
    from backend.mcp_server.tools.prd import prd_actualizar

    db = AsyncMock()
    p = _prd_obj()
    actualizar = mocker.patch("backend.mcp_server.tools.prd.prd_service.actualizar", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value={"id": str(p.id)})

    await prd_actualizar(prd_id=str(uuid.uuid4()), contenido_markdown="x", estado="DESCONOCIDO")
    obj_in = actualizar.call_args.kwargs["obj_in"]
    assert "estado" not in obj_in


# ─── prd_aprobar ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_prd_aprobar_not_found_raises(mocker):
    from backend.mcp_server.tools.prd import prd_aprobar

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.aprobar", new=AsyncMock(return_value=None))

    with pytest.raises(ValueError, match="no encontrado"):
        await prd_aprobar(prd_id=str(uuid.uuid4()), aprobado_por=str(uuid.uuid4()))


@pytest.mark.asyncio
async def test_prd_aprobar_success(mocker):
    from backend.mcp_server.tools.prd import prd_aprobar

    db = AsyncMock()
    p = _prd_obj()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.aprobar", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value={"id": str(p.id)})

    result = await prd_aprobar(prd_id=str(uuid.uuid4()), aprobado_por=str(uuid.uuid4()))
    assert result["id"] == str(p.id)


# ─── prd_leer_uno ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_prd_leer_uno_returns_none(mocker):
    from backend.mcp_server.tools.prd import prd_leer_uno

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.get", new=AsyncMock(return_value=None))
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value=None)

    result = await prd_leer_uno(prd_id=str(uuid.uuid4()))
    assert result is None


@pytest.mark.asyncio
async def test_prd_leer_uno_returns_serialized(mocker):
    from backend.mcp_server.tools.prd import prd_leer_uno

    db = AsyncMock()
    p = _prd_obj()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.get", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value={"id": str(p.id)})

    result = await prd_leer_uno(prd_id=str(uuid.uuid4()))
    assert result["id"] == str(p.id)


# ─── prd_guardar_feedback ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_prd_guardar_feedback_not_found_raises(mocker):
    from backend.mcp_server.tools.prd import prd_guardar_feedback

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.registrar_feedback", new=AsyncMock(return_value=None))

    with pytest.raises(ValueError, match="no encontrado"):
        await prd_guardar_feedback(
            prd_id=str(uuid.uuid4()),
            tipo="REVISION_PUNTUAL",
            comentarios="fix section 2",
        )


@pytest.mark.asyncio
async def test_prd_guardar_feedback_success(mocker):
    from backend.mcp_server.tools.prd import prd_guardar_feedback

    db = AsyncMock()
    p = _prd_obj()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.prd.prd_service.registrar_feedback", new=AsyncMock(return_value=p))
    mocker.patch("backend.mcp_server.tools.prd._ser", return_value={"id": str(p.id)})

    result = await prd_guardar_feedback(
        prd_id=str(uuid.uuid4()),
        tipo="RECONSTRUIR",
        comentarios="complete rebuild",
    )
    assert result["id"] == str(p.id)


@pytest.mark.asyncio
async def test_prd_guardar_feedback_invalid_tipo_raises(mocker):
    from backend.mcp_server.tools.prd import prd_guardar_feedback
    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.prd.get_session", return_value=_make_session_ctx(db)())
    with pytest.raises(ValueError):
        await prd_guardar_feedback(
            prd_id=str(uuid.uuid4()),
            tipo="TIPO_INVALIDO",
            comentarios="comments",
        )
