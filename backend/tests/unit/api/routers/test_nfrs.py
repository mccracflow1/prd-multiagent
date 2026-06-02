"""Unit tests for backend/api/routers/nfrs.py — ≥90% coverage."""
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


nfrs_module = _load("nfrs")
_svc = sys.modules["backend.services"].nfr_service

FEATURE_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
NFR_ID     = uuid.UUID("44444444-4444-4444-4444-444444444444")
NOW_STR    = "2024-01-01T12:00:00+00:00"


def _make_nfr(**ov):
    base = dict(id=NFR_ID, feature_id=FEATURE_ID, metrica="p99", valor=200.0,
                unidad="ms", tipo="LATENCIA", estado="BORRADOR", creado_en=NOW_STR)
    base.update(ov)
    return type("NFR", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(nfrs_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_crear_nfr(client):
    _svc.create.return_value = _make_nfr()
    body = dict(feature_id=str(FEATURE_ID), metrica="p99", valor=200.0, unidad="ms", tipo="LATENCIA")
    resp = await client.post("/nfrs/", json=body)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_listar_nfrs_all(client):
    _svc.list.return_value = []
    resp = await client.get("/nfrs/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_nfrs_por_feature(client):
    _svc.listar_por_feature.return_value = []
    resp = await client.get(f"/nfrs/?feature_id={FEATURE_ID}")
    assert resp.status_code == 200
    _svc.listar_por_feature.assert_awaited()


@pytest.mark.asyncio
async def test_obtener_nfr_found(client):
    _svc.get.return_value = _make_nfr()
    resp = await client.get(f"/nfrs/{NFR_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_nfr_not_found(client):
    _svc.get.return_value = None
    resp = await client.get(f"/nfrs/{NFR_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_actualizar_nfr_found(client):
    _svc.update.return_value = _make_nfr()
    resp = await client.put(f"/nfrs/{NFR_ID}", json={"valor": 150.0})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_nfr_not_found(client):
    _svc.update.return_value = None
    resp = await client.put(f"/nfrs/{NFR_ID}", json={"valor": 150.0})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_eliminar_nfr_success(client):
    _svc.delete.return_value = True
    resp = await client.delete(f"/nfrs/{NFR_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_nfr_not_found(client):
    _svc.delete.return_value = False
    resp = await client.delete(f"/nfrs/{NFR_ID}")
    assert resp.status_code == 404
