"""Unit tests for backend/api/routers/planes.py — ≥90% coverage."""
from __future__ import annotations

import importlib.util
import sys
import uuid
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

_ROUTER_DIR = Path(__file__).parent.parent.parent.parent.parent / "api" / "routers"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(
        f"backend.api.routers.{name}", _ROUTER_DIR / f"{name}.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"backend.api.routers.{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


planes_module = _load("planes")
_svc = sys.modules["backend.services"].plan_service

FEATURE_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
PLAN_ID    = uuid.UUID("44444444-4444-4444-4444-444444444444")
USER_ID    = uuid.UUID("55555555-5555-5555-5555-555555555555")


def _make_plan(**ov):
    base = dict(id=PLAN_ID, feature_id=FEATURE_ID, componentes_desarrollo={},
                total_hus_estimadas=0, estado="BORRADOR", aprobado_por=None, aprobado_en=None, version=1)
    base.update(ov)
    return type("Plan", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(planes_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_crear_plan(client):
    _svc.create.return_value = _make_plan()
    body = dict(feature_id=str(FEATURE_ID))
    resp = await client.post("/planes-desarrollo/", json=body)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_listar_planes_all(client):
    _svc.list.return_value = []
    resp = await client.get("/planes-desarrollo/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_planes_por_feature_found(client):
    _svc.get_por_feature.return_value = _make_plan()
    resp = await client.get(f"/planes-desarrollo/?feature_id={FEATURE_ID}")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1


@pytest.mark.asyncio
async def test_listar_planes_por_feature_empty(client):
    _svc.get_por_feature.return_value = None
    resp = await client.get(f"/planes-desarrollo/?feature_id={FEATURE_ID}")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_obtener_plan_found(client):
    _svc.get.return_value = _make_plan()
    resp = await client.get(f"/planes-desarrollo/{PLAN_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_plan_not_found(client):
    _svc.get.return_value = None
    resp = await client.get(f"/planes-desarrollo/{PLAN_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_actualizar_plan_found(client):
    _svc.update.return_value = _make_plan()
    resp = await client.put(f"/planes-desarrollo/{PLAN_ID}", json={"version": 2})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_plan_not_found(client):
    _svc.update.return_value = None
    resp = await client.put(f"/planes-desarrollo/{PLAN_ID}", json={"version": 2})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_aprobar_plan_found(client):
    _svc.aprobar.return_value = _make_plan()
    resp = await client.post(f"/planes-desarrollo/{PLAN_ID}/aprobar?aprobado_por={USER_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_aprobar_plan_not_found(client):
    _svc.aprobar.return_value = None
    resp = await client.post(f"/planes-desarrollo/{PLAN_ID}/aprobar?aprobado_por={USER_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_eliminar_plan_success(client):
    _svc.delete.return_value = True
    resp = await client.delete(f"/planes-desarrollo/{PLAN_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_plan_not_found(client):
    _svc.delete.return_value = False
    resp = await client.delete(f"/planes-desarrollo/{PLAN_ID}")
    assert resp.status_code == 404
