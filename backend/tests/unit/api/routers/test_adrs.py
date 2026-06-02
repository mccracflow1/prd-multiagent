"""Unit tests for backend/api/routers/adrs.py — ≥90% coverage."""
from __future__ import annotations

import importlib.util
import sys
import uuid
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

# ── Load the router module directly via spec (avoids __init__.py chain) ───────
_ROUTER_DIR = Path(__file__).parent.parent.parent.parent.parent / "api" / "routers"


def _load_router(name: str):
    spec = importlib.util.spec_from_file_location(
        f"backend.api.routers.{name}", _ROUTER_DIR / f"{name}.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"backend.api.routers.{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


adrs_module = _load_router("adrs")

# ── Shortcuts to the stubbed service ─────────────────────────────────────────
_svc = sys.modules["backend.services"].adr_service

NOW_STR     = "2024-01-01T12:00:00+00:00"
FEATURE_ID  = uuid.UUID("11111111-1111-1111-1111-111111111111")
PROYECTO_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
ADR_ID      = uuid.UUID("44444444-4444-4444-4444-444444444444")

# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_adr(**overrides):
    base = dict(
        id=ADR_ID,
        feature_id=FEATURE_ID,
        proyecto_id=PROYECTO_ID,
        titulo="Usar PostgreSQL",
        contexto="Necesitamos una BD relacional",
        alternativas=None,
        decision_elegida="PostgreSQL",
        consecuencias="Soporte JSONB nativo",
        tipo_adr="FORMAL",
        alcance="PROYECTO",
        capa="BASE_DE_DATOS",
        grafo_origen=None,
        subagente=None,
        estado="BORRADOR",
        creado_en=NOW_STR,
    )
    base.update(overrides)
    return type("ADR", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(adrs_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=_app()), base_url="http://test"
    ) as ac:
        yield ac


# ── POST / ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_crear_adr_success(client):
    _svc.create.return_value = _make_adr()
    body = {
        "feature_id": str(FEATURE_ID),
        "proyecto_id": str(PROYECTO_ID),
        "titulo": "Usar PostgreSQL",
        "contexto": "Necesitamos una BD relacional",
        "decision_elegida": "PostgreSQL",
        "consecuencias": "Soporte JSONB nativo",
        "tipo_adr": "FORMAL",
        "alcance": "PROYECTO",
        "capa": "BASE_DE_DATOS",
    }
    resp = await client.post("/adrs/", json=body)
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_crear_adr_with_alternativas(client):
    """Covers alternativas serialization branch."""
    _svc.create.return_value = _make_adr()
    body = {
        "feature_id": str(FEATURE_ID),
        "titulo": "T",
        "contexto": "C",
        "decision_elegida": "D",
        "consecuencias": "E",
        "tipo_adr": "FORMAL",
        "alcance": "GLOBAL",
        "capa": "BACKEND",
        "alternativas": [{"titulo": "Alt1", "pros": ["p"], "contras": ["c"]}],
    }
    resp = await client.post("/adrs/", json=body)
    assert resp.status_code == 201


# ── GET / ─────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_listar_adrs_all(client):
    _svc.list.return_value = []
    resp = await client.get("/adrs/")
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_listar_adrs_por_feature(client):
    _svc.listar_por_feature.return_value = []
    resp = await client.get(f"/adrs/?feature_id={FEATURE_ID}")
    assert resp.status_code == 200
    _svc.listar_por_feature.assert_awaited()


@pytest.mark.asyncio
async def test_listar_adrs_por_proyecto(client):
    _svc.listar_por_proyecto.return_value = []
    resp = await client.get(f"/adrs/?proyecto_id={PROYECTO_ID}")
    assert resp.status_code == 200
    _svc.listar_por_proyecto.assert_awaited()


# ── GET /consulta-grafo ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_consulta_grafo(client):
    _svc.consulta_inicial_grafo.return_value = []
    resp = await client.get(f"/adrs/consulta-grafo?proyecto_id={PROYECTO_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_consulta_grafo_with_feature(client):
    _svc.consulta_inicial_grafo.return_value = []
    resp = await client.get(
        f"/adrs/consulta-grafo?proyecto_id={PROYECTO_ID}&feature_id={FEATURE_ID}"
    )
    assert resp.status_code == 200


# ── GET /consulta-capa ────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_consulta_capa(client):
    _svc.consulta_por_capa.return_value = []
    resp = await client.get(
        f"/adrs/consulta-capa?proyecto_id={PROYECTO_ID}&capas=BACKEND,INFRA"
    )
    assert resp.status_code == 200


# ── GET /{adr_id} ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_obtener_adr_found(client):
    _svc.get.return_value = _make_adr()
    resp = await client.get(f"/adrs/{ADR_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_adr_not_found(client):
    _svc.get.return_value = None
    resp = await client.get(f"/adrs/{ADR_ID}")
    assert resp.status_code == 404


# ── PUT /{adr_id} ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_actualizar_adr_found(client):
    _svc.update.return_value = _make_adr()
    resp = await client.put(f"/adrs/{ADR_ID}", json={"titulo": "Nuevo"})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_adr_not_found(client):
    _svc.update.return_value = None
    resp = await client.put(f"/adrs/{ADR_ID}", json={"titulo": "X"})
    assert resp.status_code == 404


# ── DELETE /{adr_id} ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_eliminar_adr_success(client):
    _svc.delete.return_value = True
    resp = await client.delete(f"/adrs/{ADR_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_adr_not_found(client):
    _svc.delete.return_value = False
    resp = await client.delete(f"/adrs/{ADR_ID}")
    assert resp.status_code == 404
