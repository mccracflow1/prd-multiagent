"""Unit tests for backend/api/routers/artefactos.py — ≥90% coverage."""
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


artefactos_module = _load("artefactos")
_svc = sys.modules["backend.services"].artefacto_service

FEATURE_ID    = uuid.UUID("11111111-1111-1111-1111-111111111111")
ARTEFACTO_ID  = uuid.UUID("44444444-4444-4444-4444-444444444444")
NOW_STR       = "2024-01-01T12:00:00+00:00"


def _make_art(**ov):
    base = dict(
        id=ARTEFACTO_ID, feature_id=FEATURE_ID, grafo_id="g1",
        tipo_artefacto="SE_DIAG", contenido={}, version=1, creado_en=NOW_STR,
    )
    base.update(ov)
    return type("Art", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(artefactos_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_crear_artefacto(client):
    _svc.create.return_value = _make_art()
    body = dict(feature_id=str(FEATURE_ID), grafo_id="g1", tipo_artefacto="SE_DIAG", contenido={})
    resp = await client.post("/artefactos-memoria/", json=body)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_upsert_artefacto(client):
    _svc.upsert.return_value = _make_art()
    body = dict(feature_id=str(FEATURE_ID), grafo_id="g1", tipo_artefacto="SE_DIAG", contenido={})
    resp = await client.post("/artefactos-memoria/upsert", json=body)
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_artefactos_all(client):
    _svc.list.return_value = []
    resp = await client.get("/artefactos-memoria/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_artefactos_por_feature(client):
    _svc.listar_por_feature.return_value = []
    resp = await client.get(f"/artefactos-memoria/?feature_id={FEATURE_ID}")
    assert resp.status_code == 200
    _svc.listar_por_feature.assert_awaited()


@pytest.mark.asyncio
async def test_get_ultimo_por_tipo(client):
    _svc.get_ultimo_por_tipo.return_value = _make_art()
    resp = await client.get(f"/artefactos-memoria/ultimo?feature_id={FEATURE_ID}&tipo=SE_DIAG")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_get_ultimo_por_tipo_none(client):
    _svc.get_ultimo_por_tipo.return_value = None
    resp = await client.get(f"/artefactos-memoria/ultimo?feature_id={FEATURE_ID}&tipo=SE_DIAG")
    assert resp.status_code == 200
    assert resp.json() is None


@pytest.mark.asyncio
async def test_obtener_artefacto_found(client):
    _svc.get.return_value = _make_art()
    resp = await client.get(f"/artefactos-memoria/{ARTEFACTO_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_artefacto_not_found(client):
    _svc.get.return_value = None
    resp = await client.get(f"/artefactos-memoria/{ARTEFACTO_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_actualizar_artefacto_found(client):
    _svc.update.return_value = _make_art()
    resp = await client.put(f"/artefactos-memoria/{ARTEFACTO_ID}", json={"version": 2})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_artefacto_not_found(client):
    _svc.update.return_value = None
    resp = await client.put(f"/artefactos-memoria/{ARTEFACTO_ID}", json={"version": 2})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_eliminar_artefacto_success(client):
    _svc.delete.return_value = True
    resp = await client.delete(f"/artefactos-memoria/{ARTEFACTO_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_artefacto_not_found(client):
    _svc.delete.return_value = False
    resp = await client.delete(f"/artefactos-memoria/{ARTEFACTO_ID}")
    assert resp.status_code == 404
