"""Unit tests for backend/api/routers/proyectos.py — ≥90% coverage."""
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


proyectos_module = _load("proyectos")
_svc = sys.modules["backend.services"].proyecto_service

OWNER_ID    = uuid.UUID("33333333-3333-3333-3333-333333333333")
PROYECTO_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
NOW_STR     = "2024-01-01T12:00:00+00:00"


def _make_proj(**ov):
    base = dict(id=PROYECTO_ID, nombre="BotSquad", descripcion=None,
                propietario_id=OWNER_ID, creado_en=NOW_STR, actualizado_en=NOW_STR)
    base.update(ov)
    return type("Proj", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(proyectos_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_crear_proyecto(client):
    _svc.create.return_value = _make_proj()
    body = dict(nombre="BotSquad", propietario_id=str(OWNER_ID))
    resp = await client.post("/proyectos/", json=body)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_listar_proyectos(client):
    _svc.list.return_value = []
    resp = await client.get("/proyectos/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_proyectos_por_propietario(client):
    _svc.list.return_value = [_make_proj()]
    resp = await client.get(f"/proyectos/?propietario_id={OWNER_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_proyecto_found(client):
    _svc.get.return_value = _make_proj()
    resp = await client.get(f"/proyectos/{PROYECTO_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_proyecto_not_found(client):
    _svc.get.return_value = None
    resp = await client.get(f"/proyectos/{PROYECTO_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_actualizar_proyecto_found(client):
    _svc.update.return_value = _make_proj()
    resp = await client.put(f"/proyectos/{PROYECTO_ID}", json={"nombre": "Nuevo"})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_proyecto_not_found(client):
    _svc.update.return_value = None
    resp = await client.put(f"/proyectos/{PROYECTO_ID}", json={"nombre": "X"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_eliminar_proyecto_success(client):
    _svc.delete.return_value = True
    resp = await client.delete(f"/proyectos/{PROYECTO_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_proyecto_not_found(client):
    _svc.delete.return_value = False
    resp = await client.delete(f"/proyectos/{PROYECTO_ID}")
    assert resp.status_code == 404
