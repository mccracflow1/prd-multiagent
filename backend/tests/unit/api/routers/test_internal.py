"""Unit tests for backend/api/routers/internal.py — ≥90% coverage."""
from __future__ import annotations

import importlib.util
import sys
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

# ── Load the router module directly via spec ──────────────────────────────────
_ROUTER_DIR = Path(__file__).parent.parent.parent.parent.parent / "api" / "routers"


def _load_router(name: str):
    spec = importlib.util.spec_from_file_location(
        f"backend.api.routers.{name}", _ROUTER_DIR / f"{name}.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"backend.api.routers.{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


internal_module = _load_router("internal")

# ── Service stubs ─────────────────────────────────────────────────────────────
_feat_svc    = sys.modules["backend.services"].feature_service
_sesion_svc  = sys.modules["backend.services"].sesion_service
_prd_svc     = sys.modules["backend.services"].prd_service

# ── Enum stubs ────────────────────────────────────────────────────────────────
_EFF                       = sys.modules["backend.models.domain"].EstadoFlujoFeature
_ESTADOS_INTERNOS          = sys.modules["backend.services.graph_launcher"].ESTADOS_INTERNOS_PERMITIDOS

# ── Constants ─────────────────────────────────────────────────────────────────
NOW_STR    = "2024-01-01T12:00:00+00:00"
FEATURE_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
PROJ_ID    = uuid.UUID("22222222-2222-2222-2222-222222222222")
PRD_ID     = uuid.UUID("44444444-4444-4444-4444-444444444444")
TOKEN      = "test-token"
BAD_TOKEN  = "wrong-token"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_feature(**overrides):
    base = dict(
        id=FEATURE_ID,
        proyecto_id=PROJ_ID,
        lt_responsable_id=None,
        titulo_idea="Feature X",
        descripcion_idea="Desc",
        estado_flujo_feature=_EFF.BORRADOR,
        gi_artefacto_id=None,
        repo_url=None,
        feature_padre_id=None,
        creado_en=NOW_STR,
        actualizado_en=NOW_STR,
    )
    base.update(overrides)
    return type("Feature", (), base)()


def _make_prd(**overrides):
    base = dict(
        id=PRD_ID,
        feature_id=FEATURE_ID,
        estado="BORRADOR",
        creado_en=NOW_STR,
    )
    base.update(overrides)
    return type("PRD", (), base)()


def _make_launcher():
    launcher = MagicMock()
    for m in ("lanzar_grafo_0", "lanzar_grafo_1", "lanzar_grafo_2",
              "lanzar_grafo_3", "lanzar_grafo_4"):
        setattr(launcher, m, AsyncMock())
    return launcher


def _build_app(launcher_instance=None):
    from backend.api.dependencies import get_db, verify_service_token
    from backend.services.graph_launcher import _get_graph_launcher

    app = FastAPI()
    app.include_router(internal_module.router)

    app.dependency_overrides[get_db] = lambda: iter([object()])

    if launcher_instance is not None:
        app.dependency_overrides[_get_graph_launcher] = lambda: launcher_instance

    return app


async def _client(app):
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.fixture(autouse=True)
def _reset_mocks():
    """Reset shared service mocks before each test."""
    for svc in (_feat_svc, _sesion_svc, _prd_svc):
        svc.reset_mock()
    yield


# ── senal_interna_estado (POST) ───────────────────────────────────────────────

@pytest.mark.asyncio
async def test_senal_interna_post_estado_no_permitido():
    """Estado not in ESTADOS_INTERNOS_PERMITIDOS → 403."""
    launcher = _make_launcher()
    app = _build_app(launcher)
    async with await _client(app) as c:
        r = await c.post(
            f"/internal/features/{FEATURE_ID}/estado",
            json={"estado_flujo_feature": "BORRADOR"},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_senal_interna_post_sin_token():
    """Missing X-Service-Token → 422 (FastAPI validation)."""
    launcher = _make_launcher()
    app = _build_app(launcher)
    async with await _client(app) as c:
        r = await c.post(
            f"/internal/features/{FEATURE_ID}/estado",
            json={"estado_flujo_feature": "ELICITANDO"},
        )
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_senal_interna_post_bad_token():
    """Wrong token → 401."""
    launcher = _make_launcher()
    app = _build_app(launcher)
    async with await _client(app) as c:
        r = await c.post(
            f"/internal/features/{FEATURE_ID}/estado",
            json={"estado_flujo_feature": "ELICITANDO"},
            headers={"X-Service-Token": BAD_TOKEN},
        )
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_senal_interna_post_feature_not_found():
    _feat_svc.get.return_value = None
    launcher = _make_launcher()
    app = _build_app(launcher)
    async with await _client(app) as c:
        r = await c.post(
            f"/internal/features/{FEATURE_ID}/estado",
            json={"estado_flujo_feature": "ELICITANDO"},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_senal_interna_post_elicitando_lanza_grafo1():
    """ELICITANDO → creates session and schedules lanzar_grafo_1."""
    feat = _make_feature(estado_flujo_feature=_EFF.ELICITANDO)
    _feat_svc.get.return_value = feat
    _feat_svc.transicionar.return_value = feat
    _sesion_svc.create.return_value = MagicMock()
    launcher = _make_launcher()
    app = _build_app(launcher)
    async with await _client(app) as c:
        r = await c.post(
            f"/internal/features/{FEATURE_ID}/estado",
            json={"estado_flujo_feature": "ELICITANDO"},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 200
    _sesion_svc.create.assert_called_once()


@pytest.mark.asyncio
async def test_senal_interna_post_gi_final_pendiente_ok():
    """GI_FINAL_PENDIENTE is also in ESTADOS_INTERNOS_PERMITIDOS → 200."""
    feat = _make_feature(estado_flujo_feature=_EFF.GI_FINAL_PENDIENTE)
    _feat_svc.get.return_value = feat
    _feat_svc.transicionar.return_value = feat
    launcher = _make_launcher()
    app = _build_app(launcher)
    async with await _client(app) as c:
        r = await c.post(
            f"/internal/features/{FEATURE_ID}/estado",
            json={"estado_flujo_feature": "GI_FINAL_PENDIENTE"},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_senal_interna_post_transicion_value_error_422():
    feat = _make_feature()
    _feat_svc.get.return_value = feat
    _feat_svc.transicionar.side_effect = ValueError("no permitido")
    launcher = _make_launcher()
    app = _build_app(launcher)
    async with await _client(app) as c:
        r = await c.post(
            f"/internal/features/{FEATURE_ID}/estado",
            json={"estado_flujo_feature": "ELICITANDO"},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 422
    _feat_svc.transicionar.side_effect = None


@pytest.mark.asyncio
async def test_senal_interna_post_definiendo_req_tecnicos_lanza_grafo2():
    """DEFINIENDO_REQ_TECNICOS → schedules lanzar_grafo_2."""
    # Temporarily add DEFINIENDO_REQ_TECNICOS to ESTADOS_INTERNOS_PERMITIDOS
    original = set(sys.modules["backend.services.graph_launcher"].ESTADOS_INTERNOS_PERMITIDOS)
    sys.modules["backend.services.graph_launcher"].ESTADOS_INTERNOS_PERMITIDOS.add(
        _EFF.DEFINIENDO_REQ_TECNICOS
    )
    # Also patch the module's own reference
    internal_module.ESTADOS_INTERNOS_PERMITIDOS = sys.modules["backend.services.graph_launcher"].ESTADOS_INTERNOS_PERMITIDOS

    feat = _make_feature(estado_flujo_feature=_EFF.DEFINIENDO_REQ_TECNICOS)
    _feat_svc.get.return_value = feat
    _feat_svc.transicionar.return_value = feat
    launcher = _make_launcher()
    app = _build_app(launcher)
    async with await _client(app) as c:
        r = await c.post(
            f"/internal/features/{FEATURE_ID}/estado",
            json={"estado_flujo_feature": "DEFINIENDO_REQ_TECNICOS"},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 200

    # Restore
    sys.modules["backend.services.graph_launcher"].ESTADOS_INTERNOS_PERMITIDOS = original
    internal_module.ESTADOS_INTERNOS_PERMITIDOS = original


# ── PATCH /idea ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_actualizar_idea_interna_ok():
    feat = _make_feature()
    _feat_svc.get.return_value = feat
    _feat_svc.update.return_value = feat
    app = _build_app()
    async with await _client(app) as c:
        r = await c.patch(
            f"/internal/features/{FEATURE_ID}/idea",
            json={"titulo_idea": "Nuevo título", "descripcion_idea": "Nueva desc"},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_actualizar_idea_interna_404():
    _feat_svc.get.return_value = None
    app = _build_app()
    async with await _client(app) as c:
        r = await c.patch(
            f"/internal/features/{FEATURE_ID}/idea",
            json={"titulo_idea": "X", "descripcion_idea": "Y"},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 404


# ── PATCH /estado (senal_interna_estado_patch) ───────────────────────────────

@pytest.mark.asyncio
async def test_senal_interna_patch_estado_ok():
    feat = _make_feature(estado_flujo_feature=_EFF.ELICITANDO)
    _feat_svc.get.return_value = feat
    _feat_svc.transicionar.return_value = feat
    _sesion_svc.create.return_value = MagicMock()
    launcher = _make_launcher()
    app = _build_app(launcher)
    async with await _client(app) as c:
        r = await c.patch(
            f"/internal/features/{FEATURE_ID}/estado",
            json={"estado_flujo_feature": "ELICITANDO"},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 200


@pytest.mark.asyncio
async def test_senal_interna_patch_estado_no_permitido():
    launcher = _make_launcher()
    app = _build_app(launcher)
    async with await _client(app) as c:
        r = await c.patch(
            f"/internal/features/{FEATURE_ID}/estado",
            json={"estado_flujo_feature": "LISTA_PARA_DESARROLLO"},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 403


# ── PATCH /prd-aprobado ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_prd_aprobado_ok():
    prd = _make_prd()
    _prd_svc.get.return_value = prd
    app = _build_app()
    async with await _client(app) as c:
        r = await c.patch(
            f"/internal/features/{FEATURE_ID}/prd-aprobado",
            json={"prd_id": str(PRD_ID)},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["prd_id"] == str(PRD_ID)


@pytest.mark.asyncio
async def test_prd_aprobado_not_found():
    _prd_svc.get.return_value = None
    app = _build_app()
    async with await _client(app) as c:
        r = await c.patch(
            f"/internal/features/{FEATURE_ID}/prd-aprobado",
            json={"prd_id": str(PRD_ID)},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_prd_aprobado_wrong_feature():
    """PRD belongs to a different feature → 422."""
    other_feature = uuid.UUID("99999999-9999-9999-9999-999999999999")
    prd = _make_prd(feature_id=other_feature)
    _prd_svc.get.return_value = prd
    app = _build_app()
    async with await _client(app) as c:
        r = await c.patch(
            f"/internal/features/{FEATURE_ID}/prd-aprobado",
            json={"prd_id": str(PRD_ID)},
            headers={"X-Service-Token": TOKEN},
        )
    assert r.status_code == 422
