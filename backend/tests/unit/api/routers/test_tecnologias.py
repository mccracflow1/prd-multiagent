"""Unit tests for backend/api/routers/tecnologias.py — ≥90% coverage."""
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


tecnologias_module = _load("tecnologias")
_svc = sys.modules["backend.services"].tecnologia_service

COMP_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
TEC_ID  = uuid.UUID("44444444-4444-4444-4444-444444444444")
NOW_STR = "2024-01-01T12:00:00+00:00"


def _make_tec(**ov):
    base = dict(id=TEC_ID, componente_tecnico_id=COMP_ID, nombre="FastAPI",
                version="0.115", justificacion=None, creado_en=NOW_STR)
    base.update(ov)
    return type("Tec", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(tecnologias_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_crear_tecnologia(client):
    _svc.create.return_value = _make_tec()
    body = dict(componente_tecnico_id=str(COMP_ID), nombre="FastAPI")
    resp = await client.post("/tecnologias/", json=body)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_listar_tecnologias(client):
    _svc.list.return_value = []
    resp = await client.get("/tecnologias/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_tecnologias_paginacion(client):
    _svc.list.return_value = []
    resp = await client.get("/tecnologias/?skip=0&limit=10")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_tecnologia_found(client):
    _svc.get.return_value = _make_tec()
    resp = await client.get(f"/tecnologias/{TEC_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_tecnologia_not_found(client):
    _svc.get.return_value = None
    resp = await client.get(f"/tecnologias/{TEC_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_actualizar_tecnologia_found(client):
    _svc.update.return_value = _make_tec()
    resp = await client.put(f"/tecnologias/{TEC_ID}", json={"version": "0.116"})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_tecnologia_not_found(client):
    _svc.update.return_value = None
    resp = await client.put(f"/tecnologias/{TEC_ID}", json={"version": "0.116"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_eliminar_tecnologia_success(client):
    _svc.delete.return_value = True
    resp = await client.delete(f"/tecnologias/{TEC_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_tecnologia_not_found(client):
    _svc.delete.return_value = False
    resp = await client.delete(f"/tecnologias/{TEC_ID}")
    assert resp.status_code == 404
