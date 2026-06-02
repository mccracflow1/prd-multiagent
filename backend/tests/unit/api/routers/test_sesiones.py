"""Unit tests for backend/api/routers/sesiones.py — ≥90% coverage."""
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


sesiones_module = _load("sesiones")
_svc = sys.modules["backend.services"].sesion_service

FEATURE_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
SESION_ID  = uuid.UUID("44444444-4444-4444-4444-444444444444")
NOW_STR    = "2024-01-01T12:00:00+00:00"


def _make_sesion(**ov):
    base = dict(id=SESION_ID, feature_id=FEATURE_ID, estado="ACTIVA",
                numero_rondas=0, iniciada_en=NOW_STR, cerrada_en=None)
    base.update(ov)
    return type("Sesion", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(sesiones_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_crear_sesion(client):
    _svc.create.return_value = _make_sesion()
    body = dict(feature_id=str(FEATURE_ID), numero_rondas=0)
    resp = await client.post("/sesiones-elicitacion/", json=body)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_listar_sesiones_all(client):
    _svc.list.return_value = []
    resp = await client.get("/sesiones-elicitacion/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_sesiones_por_feature(client):
    _svc.listar_por_feature.return_value = []
    resp = await client.get(f"/sesiones-elicitacion/?feature_id={FEATURE_ID}")
    assert resp.status_code == 200
    _svc.listar_por_feature.assert_awaited()


@pytest.mark.asyncio
async def test_obtener_sesion_found(client):
    _svc.get.return_value = _make_sesion()
    resp = await client.get(f"/sesiones-elicitacion/{SESION_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_sesion_not_found(client):
    _svc.get.return_value = None
    resp = await client.get(f"/sesiones-elicitacion/{SESION_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_actualizar_sesion_found(client):
    _svc.update.return_value = _make_sesion()
    resp = await client.put(f"/sesiones-elicitacion/{SESION_ID}", json={"numero_rondas": 1})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_sesion_not_found(client):
    _svc.update.return_value = None
    resp = await client.put(f"/sesiones-elicitacion/{SESION_ID}", json={"numero_rondas": 1})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_cerrar_sesion_found(client):
    _svc.cerrar.return_value = _make_sesion(estado="CERRADA")
    resp = await client.post(f"/sesiones-elicitacion/{SESION_ID}/cerrar")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_cerrar_sesion_not_found(client):
    _svc.cerrar.return_value = None
    resp = await client.post(f"/sesiones-elicitacion/{SESION_ID}/cerrar")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_eliminar_sesion_success(client):
    _svc.delete.return_value = True
    resp = await client.delete(f"/sesiones-elicitacion/{SESION_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_sesion_not_found(client):
    _svc.delete.return_value = False
    resp = await client.delete(f"/sesiones-elicitacion/{SESION_ID}")
    assert resp.status_code == 404
