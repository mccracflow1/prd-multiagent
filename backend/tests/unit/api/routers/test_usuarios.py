"""Unit tests for backend/api/routers/usuarios.py — ≥90% coverage."""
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


usuarios_module = _load("usuarios")
_svc = sys.modules["backend.services"].usuario_service

USER_ID = uuid.UUID("44444444-4444-4444-4444-444444444444")


def _make_user(**ov):
    base = dict(id=USER_ID, nombre="Ana", email="ana@test.com", rol="PO")
    base.update(ov)
    return type("User", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(usuarios_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_crear_usuario_with_password(client):
    _svc.create.return_value = _make_user()
    body = dict(nombre="Ana", email="ana@test.com", rol="PO", password="secret")
    resp = await client.post("/usuarios/", json=body)
    assert resp.status_code == 201
    # verify hashed_password was set via the service call
    call_kwargs = _svc.create.call_args
    assert "hashed_password" in call_kwargs.kwargs.get("obj_in", {})


@pytest.mark.asyncio
async def test_crear_usuario_without_password(client):
    _svc.create.return_value = _make_user()
    body = dict(nombre="Ana", email="ana@test.com", rol="PO")
    resp = await client.post("/usuarios/", json=body)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_listar_usuarios(client):
    _svc.list.return_value = []
    resp = await client.get("/usuarios/")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_listar_usuarios_paginacion(client):
    _svc.list.return_value = []
    resp = await client.get("/usuarios/?skip=5&limit=20")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_usuario_found(client):
    _svc.get.return_value = _make_user()
    resp = await client.get(f"/usuarios/{USER_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_usuario_not_found(client):
    _svc.get.return_value = None
    resp = await client.get(f"/usuarios/{USER_ID}")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_actualizar_usuario_found(client):
    _svc.update.return_value = _make_user()
    resp = await client.put(f"/usuarios/{USER_ID}", json={"nombre": "Beta"})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_usuario_not_found(client):
    _svc.update.return_value = None
    resp = await client.put(f"/usuarios/{USER_ID}", json={"nombre": "Beta"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_eliminar_usuario_success(client):
    _svc.delete.return_value = True
    resp = await client.delete(f"/usuarios/{USER_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_usuario_not_found(client):
    _svc.delete.return_value = False
    resp = await client.delete(f"/usuarios/{USER_ID}")
    assert resp.status_code == 404
