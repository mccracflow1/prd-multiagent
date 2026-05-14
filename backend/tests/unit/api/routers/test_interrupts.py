"""Unit tests for backend/api/routers/interrupts.py — ≥90% coverage."""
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


interrupts_module = _load("interrupts")
_svc = sys.modules["backend.services"].interrupt_service

FEATURE_ID   = uuid.UUID("11111111-1111-1111-1111-111111111111")
INTERRUPT_ID = uuid.UUID("44444444-4444-4444-4444-444444444444")
NOW_STR      = "2024-01-01T12:00:00+00:00"


_EstadoInterruptHITL = sys.modules["backend.models.domain"].EstadoInterruptHITL


def _make_interrupt(estado=None, feature_id=None, **ov):
    fid = feature_id or FEATURE_ID
    base = dict(
        id=INTERRUPT_ID, feature_id=fid, grafo_id="g1", thread_id="t1",
        tipo="TANDA_PREGUNTAS", estado=estado or _EstadoInterruptHITL.ESPERANDO_RESPUESTA,
        payload=None, respuesta=None, creado_en=NOW_STR, respondido_en=None,
    )
    base.update(ov)
    return type("Interrupt", (), base)()


def _app():
    from backend.api.dependencies import get_db
    app = FastAPI()
    app.include_router(interrupts_module.router)
    app.dependency_overrides[get_db] = lambda: iter([object()])
    return app


@pytest.fixture()
async def client():
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as ac:
        yield ac


# ── POST /interrupts/ ─────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_crear_interrupt(client):
    _svc.create.return_value = _make_interrupt()
    body = dict(feature_id=str(FEATURE_ID), grafo_id="g1", thread_id="t1", tipo="TANDA_PREGUNTAS")
    resp = await client.post("/interrupts/", json=body)
    assert resp.status_code == 201


# ── GET /features/{fid}/hitl/activo ──────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_interrupt_activo_found(client):
    _svc.get_activo.return_value = _make_interrupt()
    resp = await client.get(f"/features/{FEATURE_ID}/hitl/activo")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_get_interrupt_activo_none(client):
    _svc.get_activo.return_value = None
    resp = await client.get(f"/features/{FEATURE_ID}/hitl/activo")
    assert resp.status_code == 200
    assert resp.json() is None


# ── POST /features/{fid}/hitl/responder ──────────────────────────────────────

@pytest.mark.asyncio
async def test_responder_interrupt_success(client):
    _svc.get.return_value = _make_interrupt(estado=_EstadoInterruptHITL.ESPERANDO_RESPUESTA)
    _svc.responder.return_value = _make_interrupt(estado=_EstadoInterruptHITL.RESPONDIDO)
    body = dict(interrupt_id=str(INTERRUPT_ID), respuesta="Sí, proceder", rol="PO")
    resp = await client.post(f"/features/{FEATURE_ID}/hitl/responder", json=body)
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_responder_interrupt_not_found(client):
    _svc.get.return_value = None
    body = dict(interrupt_id=str(INTERRUPT_ID), respuesta="X", rol="PO")
    resp = await client.post(f"/features/{FEATURE_ID}/hitl/responder", json=body)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_responder_interrupt_wrong_feature(client):
    other_fid = uuid.UUID("99999999-9999-9999-9999-999999999999")
    _svc.get.return_value = _make_interrupt(feature_id=other_fid)
    body = dict(interrupt_id=str(INTERRUPT_ID), respuesta="X", rol="PO")
    resp = await client.post(f"/features/{FEATURE_ID}/hitl/responder", json=body)
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_responder_interrupt_ya_respondido(client):
    _svc.get.return_value = _make_interrupt(estado=_EstadoInterruptHITL.PROCESADO)
    body = dict(interrupt_id=str(INTERRUPT_ID), respuesta="X", rol="PO")
    resp = await client.post(f"/features/{FEATURE_ID}/hitl/responder", json=body)
    assert resp.status_code == 409


# ── GET /interrupts/{interrupt_id} ────────────────────────────────────────────

@pytest.mark.asyncio
async def test_obtener_interrupt_found(client):
    _svc.get.return_value = _make_interrupt()
    resp = await client.get(f"/interrupts/{INTERRUPT_ID}")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_obtener_interrupt_not_found(client):
    _svc.get.return_value = None
    resp = await client.get(f"/interrupts/{INTERRUPT_ID}")
    assert resp.status_code == 404


# ── PUT /interrupts/{interrupt_id} ────────────────────────────────────────────

@pytest.mark.asyncio
async def test_actualizar_interrupt_found(client):
    _svc.update.return_value = _make_interrupt()
    resp = await client.put(f"/interrupts/{INTERRUPT_ID}", json={"estado": "PROCESADO"})
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_interrupt_not_found(client):
    _svc.update.return_value = None
    resp = await client.put(f"/interrupts/{INTERRUPT_ID}", json={"estado": "PROCESADO"})
    assert resp.status_code == 404


# ── DELETE /interrupts/{interrupt_id} ─────────────────────────────────────────

@pytest.mark.asyncio
async def test_eliminar_interrupt_success(client):
    _svc.delete.return_value = True
    resp = await client.delete(f"/interrupts/{INTERRUPT_ID}")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_eliminar_interrupt_not_found(client):
    _svc.delete.return_value = False
    resp = await client.delete(f"/interrupts/{INTERRUPT_ID}")
    assert resp.status_code == 404


# ── PATCH /interrupts/{interrupt_id}/procesar ─────────────────────────────────

@pytest.mark.asyncio
async def test_procesar_interrupt_success(client):
    _svc.get.return_value = _make_interrupt(estado=_EstadoInterruptHITL.ESPERANDO_RESPUESTA)
    result_mock = type("R", (), {"id": INTERRUPT_ID, "estado": "PROCESADO"})()
    _svc.marcar_procesado.return_value = result_mock
    resp = await client.patch(
        f"/interrupts/{INTERRUPT_ID}/procesar",
        headers={"X-Service-Token": "test-token"},
    )
    assert resp.status_code == 200
    assert resp.json()["estado"] == "PROCESADO"


@pytest.mark.asyncio
async def test_procesar_interrupt_not_found(client):
    _svc.get.return_value = None
    resp = await client.patch(
        f"/interrupts/{INTERRUPT_ID}/procesar",
        headers={"X-Service-Token": "test-token"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_procesar_interrupt_ya_procesado(client):
    _svc.get.return_value = _make_interrupt(estado="PROCESADO")
    resp = await client.patch(
        f"/interrupts/{INTERRUPT_ID}/procesar",
        headers={"X-Service-Token": "test-token"},
    )
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_procesar_interrupt_invalid_token(client):
    resp = await client.patch(
        f"/interrupts/{INTERRUPT_ID}/procesar",
        headers={"X-Service-Token": "wrong-token"},
    )
    assert resp.status_code == 401
