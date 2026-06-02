"""Unit tests for backend/api/routers/historias.py — ≥90% coverage."""
from __future__ import annotations

import importlib.util
import sys
import uuid
from datetime import datetime, timezone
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


historias_module = _load("historias")
_svc = sys.modules["backend.services"].historia_service

PLAN_ID     = uuid.UUID("22222222-2222-2222-2222-222222222222")
HISTORIA_ID = uuid.UUID("44444444-4444-4444-4444-444444444444")
NOW_STR     = "2024-01-01T12:00:00+00:00"


def _make_hu(**ov):
    base = dict(
        id=HISTORIA_ID, plan_desarrollo_id=PLAN_ID,
        titulo="Login", descripcion="Como usuario...",
        worker_responsable=None, componente_desarrollo=None,
        estado="BORRADOR", comentario_po=None, creada_en=NOW_STR,
        criterios=[],
    )
    base.update(ov)
    return type("HU", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(historias_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_crear_historia(client):
    _svc.create.return_value = _make_hu()
    body = dict(plan_desarrollo_id=str(PLAN_ID), titulo="Login", descripcion="Como usuario...")
    resp = await client.post("/historias-usuario/", json=body)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_listar_historias_all(client):
    _svc.list.return_value = []
    resp = await client.get("/historias-usuario/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_historias_por_plan(client):
    _svc.listar_por_plan.return_value = []
    resp = await client.get(f"/historias-usuario/?plan_desarrollo_id={PLAN_ID}")
    assert resp.status_code == 200
    _svc.listar_por_plan.assert_awaited()


@pytest.mark.asyncio
async def test_obtener_historia_found(client):
    _svc.get.return_value = _make_hu()
    resp = await client.get(f"/historias-usuario/{HISTORIA_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_historia_not_found(client):
    _svc.get.return_value = None
    resp = await client.get(f"/historias-usuario/{HISTORIA_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_actualizar_historia_found(client):
    _svc.update.return_value = _make_hu()
    resp = await client.patch(f"/historias-usuario/{HISTORIA_ID}", json={"estado": "APROBADA"})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_historia_not_found(client):
    _svc.update.return_value = None
    resp = await client.patch(f"/historias-usuario/{HISTORIA_ID}", json={"estado": "APROBADA"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_eliminar_historia_success(client):
    _svc.delete.return_value = True
    resp = await client.delete(f"/historias-usuario/{HISTORIA_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_historia_not_found(client):
    _svc.delete.return_value = False
    resp = await client.delete(f"/historias-usuario/{HISTORIA_ID}")
    assert resp.status_code == 404
