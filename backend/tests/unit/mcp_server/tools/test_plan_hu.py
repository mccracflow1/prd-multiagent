"""Unit tests for backend.mcp_server.tools.plan_hu."""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, call

import pytest

from backend.database import DatabaseSessionError


def _make_session_ctx(db_mock):
    @asynccontextmanager
    async def _ctx():
        yield db_mock
    return _ctx


def _plan_obj():
    obj = MagicMock()
    obj.id = uuid.uuid4()
    return obj


def _hu_obj(hid=None):
    obj = MagicMock()
    obj.id = hid or uuid.uuid4()
    return obj


def _criterio_obj(cid=None):
    obj = MagicMock()
    obj.id = cid or uuid.uuid4()
    return obj


# ─── plan_crear ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_plan_crear_success(mocker):
    from backend.mcp_server.tools.plan_hu import plan_crear

    db = AsyncMock()
    plan = _plan_obj()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.plan_service.upsert", new=AsyncMock(return_value=plan))
    mocker.patch("backend.mcp_server.tools.plan_hu._ser", return_value={"id": str(plan.id)})

    result = await plan_crear(
        feature_id=str(uuid.uuid4()),
        componentes_desarrollo={"objetivos": []},
        total_hus_estimadas=5,
    )
    assert result["id"] == str(plan.id)


# ─── plan_leer ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_plan_leer_returns_none(mocker):
    from backend.mcp_server.tools.plan_hu import plan_leer

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.plan_service.get_por_feature", new=AsyncMock(return_value=None))
    mocker.patch("backend.mcp_server.tools.plan_hu._ser", return_value=None)

    result = await plan_leer(feature_id=str(uuid.uuid4()))
    assert result is None


# ─── plan_aprobar ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_plan_aprobar_not_found_raises(mocker):
    from backend.mcp_server.tools.plan_hu import plan_aprobar

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.plan_service.aprobar", new=AsyncMock(return_value=None))

    with pytest.raises(ValueError, match="no encontrado"):
        await plan_aprobar(plan_id=str(uuid.uuid4()))


@pytest.mark.asyncio
async def test_plan_aprobar_success(mocker):
    from backend.mcp_server.tools.plan_hu import plan_aprobar

    db = AsyncMock()
    plan = _plan_obj()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.plan_service.aprobar", new=AsyncMock(return_value=plan))
    mocker.patch("backend.mcp_server.tools.plan_hu._ser", return_value={"id": str(plan.id)})

    result = await plan_aprobar(plan_id=str(uuid.uuid4()), aprobado_por=str(uuid.uuid4()))
    assert result["id"] == str(plan.id)


@pytest.mark.asyncio
async def test_plan_aprobar_without_aprobado_por(mocker):
    from backend.mcp_server.tools.plan_hu import plan_aprobar

    db = AsyncMock()
    plan = _plan_obj()
    svc = mocker.patch("backend.mcp_server.tools.plan_hu.plan_service.aprobar", new=AsyncMock(return_value=plan))
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu._ser", return_value={"id": str(plan.id)})

    await plan_aprobar(plan_id=str(uuid.uuid4()))
    assert svc.call_args.kwargs["aprobado_por"] is None


# ─── hu_crear_batch ───────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_hu_crear_batch_creates_historias_and_criterios(mocker):
    from backend.mcp_server.tools.plan_hu import hu_crear_batch

    db = AsyncMock()
    hu = _hu_obj()
    criterio = _criterio_obj()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.create", new=AsyncMock(return_value=hu))
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.get", new=AsyncMock(return_value=hu))
    criterio_create = mocker.patch("backend.mcp_server.tools.plan_hu.criterio_service.create", new=AsyncMock(return_value=criterio))
    mocker.patch("backend.mcp_server.tools.plan_hu._ser", side_effect=lambda x: {"id": str(x.id)} if hasattr(x, 'id') else x)

    historias = [
        {
            "titulo": "HU1",
            "descripcion": "desc",
            "worker_responsable": "W1",
            "componente_desarrollo": "API",
            "criterios": [{"escenario": "EXITOSO", "dado": "G", "cuando": "W", "entonces": "T"}],
        }
    ]
    result = await hu_crear_batch(
        plan_desarrollo_id=str(uuid.uuid4()),
        historias=historias,
    )
    assert len(result) == 1
    criterio_create.assert_awaited_once()


@pytest.mark.asyncio
async def test_hu_crear_batch_without_criterios(mocker):
    from backend.mcp_server.tools.plan_hu import hu_crear_batch

    db = AsyncMock()
    hu = _hu_obj()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.create", new=AsyncMock(return_value=hu))
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.get", new=AsyncMock(return_value=hu))
    criterio_create = mocker.patch("backend.mcp_server.tools.plan_hu.criterio_service.create", new=AsyncMock())
    mocker.patch("backend.mcp_server.tools.plan_hu._ser", side_effect=lambda x: {"id": str(x.id)})

    await hu_crear_batch(
        plan_desarrollo_id=str(uuid.uuid4()),
        historias=[{"titulo": "HU1", "descripcion": "desc"}],
    )
    criterio_create.assert_not_awaited()


# ─── hu_leer ─────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_hu_leer_by_plan_id(mocker):
    from backend.mcp_server.tools.plan_hu import hu_leer

    db = AsyncMock()
    hu = _hu_obj()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.listar_por_plan", new=AsyncMock(return_value=[hu]))
    mocker.patch("backend.mcp_server.tools.plan_hu._ser", return_value=[{"id": str(hu.id)}])

    result = await hu_leer(plan_desarrollo_id=str(uuid.uuid4()))
    assert len(result) == 1


@pytest.mark.asyncio
async def test_hu_leer_by_hu_ids(mocker):
    from backend.mcp_server.tools.plan_hu import hu_leer

    db = AsyncMock()
    hu = _hu_obj()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.get", new=AsyncMock(return_value=hu))
    mocker.patch("backend.mcp_server.tools.plan_hu._ser", return_value=[{"id": str(hu.id)}])

    result = await hu_leer(hu_ids=[str(hu.id)])
    assert isinstance(result, list)


@pytest.mark.asyncio
async def test_hu_leer_no_params_raises():
    from backend.mcp_server.tools.plan_hu import hu_leer
    with pytest.raises((ValueError, DatabaseSessionError), match="Proporcionar"):
        await hu_leer()


@pytest.mark.asyncio
async def test_hu_leer_filters_none_from_hu_ids(mocker):
    from backend.mcp_server.tools.plan_hu import hu_leer

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.get", new=AsyncMock(return_value=None))
    mocker.patch("backend.mcp_server.tools.plan_hu._ser", return_value=[])

    result = await hu_leer(hu_ids=[str(uuid.uuid4())])
    assert result == []


# ─── hu_actualizar ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_hu_actualizar_not_found_raises(mocker):
    from backend.mcp_server.tools.plan_hu import hu_actualizar

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.update", new=AsyncMock(return_value=None))

    with pytest.raises(ValueError, match="no encontrada"):
        await hu_actualizar(hu_id=str(uuid.uuid4()), titulo="new")


@pytest.mark.asyncio
async def test_hu_actualizar_replaces_criterios(mocker):
    from backend.mcp_server.tools.plan_hu import hu_actualizar

    db = AsyncMock()
    hu = _hu_obj()
    c1 = _criterio_obj()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.update", new=AsyncMock(return_value=hu))
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.get", new=AsyncMock(return_value=hu))
    mocker.patch("backend.mcp_server.tools.plan_hu.criterio_service.listar_por_hu", new=AsyncMock(return_value=[c1]))
    criterio_delete = mocker.patch("backend.mcp_server.tools.plan_hu.criterio_service.delete", new=AsyncMock())
    criterio_create = mocker.patch("backend.mcp_server.tools.plan_hu.criterio_service.create", new=AsyncMock())
    mocker.patch("backend.mcp_server.tools.plan_hu._ser", return_value={"id": str(hu.id)})

    await hu_actualizar(
        hu_id=str(hu.id),
        criterios=[{"escenario": "EXITOSO", "dado": "G", "cuando": "W", "entonces": "T"}],
    )
    criterio_delete.assert_awaited_once()
    criterio_create.assert_awaited_once()


@pytest.mark.asyncio
async def test_hu_actualizar_without_criterios(mocker):
    from backend.mcp_server.tools.plan_hu import hu_actualizar

    db = AsyncMock()
    hu = _hu_obj()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.update", new=AsyncMock(return_value=hu))
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.get", new=AsyncMock(return_value=hu))
    criterio_svc = mocker.patch("backend.mcp_server.tools.plan_hu.criterio_service.listar_por_hu", new=AsyncMock())
    mocker.patch("backend.mcp_server.tools.plan_hu._ser", return_value={"id": str(hu.id)})

    await hu_actualizar(hu_id=str(hu.id), estado="APROBADA")
    criterio_svc.assert_not_awaited()


# ─── hu_marcar_con_prd ────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_hu_marcar_con_prd_returns_ids(mocker):
    from backend.mcp_server.tools.plan_hu import hu_marcar_con_prd

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.marcar_con_prd", new=AsyncMock())

    ids = [str(uuid.uuid4()), str(uuid.uuid4())]
    result = await hu_marcar_con_prd(hu_ids=ids)
    assert result == ids


# ─── hu_limpiar_plan ─────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_hu_limpiar_plan_returns_count(mocker):
    from backend.mcp_server.tools.plan_hu import hu_limpiar_plan

    db = AsyncMock()
    pid = str(uuid.uuid4())
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.historia_service.delete_por_plan", new=AsyncMock(return_value=7))

    result = await hu_limpiar_plan(plan_desarrollo_id=pid)
    assert result["eliminadas"] == 7
    assert result["plan_desarrollo_id"] == pid


# ─── criterio_leer ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_criterio_leer_returns_list(mocker):
    from backend.mcp_server.tools.plan_hu import criterio_leer

    db = AsyncMock()
    mocker.patch("backend.mcp_server.tools.plan_hu.get_session", return_value=_make_session_ctx(db)())
    mocker.patch("backend.mcp_server.tools.plan_hu.criterio_service.listar_por_hu", new=AsyncMock(return_value=[]))
    mocker.patch("backend.mcp_server.tools.plan_hu._ser", return_value=[])

    result = await criterio_leer(hu_id=str(uuid.uuid4()))
    assert result == []
