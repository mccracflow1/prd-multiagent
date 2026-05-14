"""Unit tests for backend/api/routers/componentes.py — ≥90% coverage."""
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


componentes_module = _load("componentes")
_csvc = sys.modules["backend.services"].componente_service
_tsvc = sys.modules["backend.services"].tecnologia_service

FEATURE_ID     = uuid.UUID("11111111-1111-1111-1111-111111111111")
COMPONENTE_ID  = uuid.UUID("44444444-4444-4444-4444-444444444444")
NOW_STR        = "2024-01-01T12:00:00+00:00"


def _make_comp(**ov):
    base = dict(id=COMPONENTE_ID, feature_id=FEATURE_ID, nombre="API", responsabilidad="REST", creado_en=NOW_STR)
    base.update(ov)
    return type("Comp", (), base)()


def _make_tec(**ov):
    base = dict(id=uuid.uuid4(), componente_tecnico_id=COMPONENTE_ID, nombre="FastAPI", version="0.115", justificacion=None, creado_en=NOW_STR)
    base.update(ov)
    return type("Tec", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(componentes_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_crear_componente(client):
    _csvc.create.return_value = _make_comp()
    body = dict(feature_id=str(FEATURE_ID), nombre="API", responsabilidad="REST")
    resp = await client.post("/componentes-tecnicos/", json=body)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_listar_componentes_all(client):
    _csvc.list.return_value = []
    resp = await client.get("/componentes-tecnicos/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_componentes_por_feature(client):
    _csvc.listar_por_feature.return_value = []
    resp = await client.get(f"/componentes-tecnicos/?feature_id={FEATURE_ID}")
    assert resp.status_code == 200
    _csvc.listar_por_feature.assert_awaited()


@pytest.mark.asyncio
async def test_obtener_componente_found(client):
    _csvc.get.return_value = _make_comp()
    resp = await client.get(f"/componentes-tecnicos/{COMPONENTE_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_componente_not_found(client):
    _csvc.get.return_value = None
    resp = await client.get(f"/componentes-tecnicos/{COMPONENTE_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_actualizar_componente_found(client):
    _csvc.update.return_value = _make_comp()
    resp = await client.put(f"/componentes-tecnicos/{COMPONENTE_ID}", json={"nombre": "Nuevo"})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_componente_not_found(client):
    _csvc.update.return_value = None
    resp = await client.put(f"/componentes-tecnicos/{COMPONENTE_ID}", json={"nombre": "X"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_eliminar_componente_success(client):
    _csvc.delete.return_value = True
    resp = await client.delete(f"/componentes-tecnicos/{COMPONENTE_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_componente_not_found(client):
    _csvc.delete.return_value = False
    resp = await client.delete(f"/componentes-tecnicos/{COMPONENTE_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_listar_tecnologias_de_componente(client):
    _tsvc.listar_por_componente.return_value = [_make_tec()]
    resp = await client.get(f"/componentes-tecnicos/{COMPONENTE_ID}/tecnologias")
    assert resp.status_code == 200
