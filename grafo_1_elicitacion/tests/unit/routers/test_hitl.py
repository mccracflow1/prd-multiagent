"""Unit tests for grafo_1.routers.hitl."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from grafo_1.app import app
from grafo_1.herramientas.mcp_interrupt import leer_interrupt_activo
from grafo_1.herramientas.mcp_gi import leer_gi_borrador
from grafo_1.herramientas.mcp_sesion import leer_sesion_activa, leer_tandas, leer_respuesta
from grafo_1.servicios.lanzador import reanudar_grafo_1

INTERRUPT_ID = "00000000-0000-0000-0000-000000000001"
FEATURE_ID = "feat-hitl"


def _client():
    return TestClient(app, raise_server_exceptions=False)


# ---------------------------------------------------------------------------
# POST /features/{id}/hitl/responder
# ---------------------------------------------------------------------------

class TestResponderHitl:
    def _body(self, tipo="RESPUESTA_TANDA", payload=None):
        return {
            "interrupt_id": INTERRUPT_ID,
            "tipo": tipo,
            "payload": payload or {"respuesta": "respuesta test"},
        }

    def test_no_interrupt_activo_returns_duplicado_ignorado(self):
        with (
            patch("grafo_1.routers.hitl.leer_interrupt_activo", new_callable=AsyncMock, return_value=None),
            patch("grafo_1.routers.hitl.ws_manager") as mock_ws,
        ):
            mock_ws.broadcast = AsyncMock()
            client = _client()
            resp = client.post(
                f"/features/{FEATURE_ID}/hitl/responder",
                json=self._body(),
            )

        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "DUPLICADO_IGNORADO"

    def test_with_interrupt_activo_returns_aceptado(self):
        interrupt_activo = {
            "id": INTERRUPT_ID,
            "estado": "ESPERANDO_RESPUESTA",
            "payload": {"preguntas": [], "items_abiertos": [], "tanda_id": "t-1"},
        }

        with (
            patch("grafo_1.routers.hitl.leer_interrupt_activo", new_callable=AsyncMock, return_value=interrupt_activo),
            patch("grafo_1.routers.hitl.reanudar_grafo_1", new_callable=AsyncMock) as mock_reanudar,
        ):
            client = _client()
            resp = client.post(
                f"/features/{FEATURE_ID}/hitl/responder",
                json=self._body(),
            )

        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ACEPTADO"

    def test_respuesta_tanda_enriches_payload_with_preguntas(self):
        interrupt_activo = {
            "id": INTERRUPT_ID,
            "estado": "ESPERANDO_RESPUESTA",
            "payload": {
                "preguntas": [{"id": "q1", "texto": "¿Cuántos?"}],
                "items_abiertos": ["item-A"],
                "tanda_id": "t-2",
            },
        }
        captured = {}

        async def _fake_reanudar(feature_id, interrupt_id, respuesta):
            captured["respuesta"] = respuesta

        with (
            patch("grafo_1.routers.hitl.leer_interrupt_activo", new_callable=AsyncMock, return_value=interrupt_activo),
            patch("grafo_1.routers.hitl.reanudar_grafo_1", side_effect=_fake_reanudar),
        ):
            client = _client()
            client.post(
                f"/features/{FEATURE_ID}/hitl/responder",
                json=self._body("RESPUESTA_TANDA", {"respuesta": "3 intentos"}),
            )

        if captured:
            payload = captured["respuesta"]["payload"]
            assert payload.get("tanda_id") == "t-2"
            assert len(payload.get("preguntas_tanda", [])) == 1


# ---------------------------------------------------------------------------
# GET /features/{id}/hitl/activo
# ---------------------------------------------------------------------------

class TestObtenerInterruptActivo:
    def test_returns_interrupt_when_present(self):
        interrupt = {"id": INTERRUPT_ID, "estado": "ESPERANDO_RESPUESTA"}

        with patch("grafo_1.routers.hitl.leer_interrupt_activo", new_callable=AsyncMock, return_value=interrupt):
            client = _client()
            resp = client.get(f"/features/{FEATURE_ID}/hitl/activo")

        assert resp.status_code == 200
        assert resp.json()["id"] == INTERRUPT_ID

    def test_returns_empty_dict_when_no_interrupt(self):
        with patch("grafo_1.routers.hitl.leer_interrupt_activo", new_callable=AsyncMock, return_value=None):
            client = _client()
            resp = client.get(f"/features/{FEATURE_ID}/hitl/activo")

        assert resp.status_code == 200
        assert resp.json() == {}


# ---------------------------------------------------------------------------
# GET /features/{id}/gi-borrador
# ---------------------------------------------------------------------------

class TestObtenerGiBorrador:
    def test_returns_gi_when_present(self):
        gi = {"featureId": FEATURE_ID, "version": "BORRADOR"}

        with patch("grafo_1.routers.hitl.leer_gi_borrador", new_callable=AsyncMock, return_value=gi):
            client = _client()
            resp = client.get(f"/features/{FEATURE_ID}/gi-borrador")

        assert resp.status_code == 200
        assert resp.json()["featureId"] == FEATURE_ID

    def test_returns_empty_dict_when_no_gi(self):
        with patch("grafo_1.routers.hitl.leer_gi_borrador", new_callable=AsyncMock, return_value=None):
            client = _client()
            resp = client.get(f"/features/{FEATURE_ID}/gi-borrador")

        assert resp.status_code == 200
        assert resp.json() == {}


# ---------------------------------------------------------------------------
# GET /features/{id}/sesion-historial
# ---------------------------------------------------------------------------

class TestObtenerSesionHistorial:
    def test_returns_empty_when_no_sesion(self):
        with patch("grafo_1.routers.hitl.leer_sesion_activa", new_callable=AsyncMock, return_value=None):
            client = _client()
            resp = client.get(f"/features/{FEATURE_ID}/sesion-historial")

        assert resp.status_code == 200
        data = resp.json()
        assert data["sesion"] is None
        assert data["tandas"] == []

    def test_returns_tandas_with_responses(self):
        sesion = {"id": "ses-1", "feature_id": FEATURE_ID}
        tandas = [{"id": "t-1", "numero_ronda": 1}, {"id": "t-2", "numero_ronda": 2}]
        respuesta = {"id": "r-1", "texto": "respuesta"}

        with (
            patch("grafo_1.routers.hitl.leer_sesion_activa", new_callable=AsyncMock, return_value=sesion),
            patch("grafo_1.routers.hitl.leer_tandas", new_callable=AsyncMock, return_value=tandas),
            patch("grafo_1.routers.hitl.leer_respuesta", new_callable=AsyncMock, return_value=respuesta),
        ):
            client = _client()
            resp = client.get(f"/features/{FEATURE_ID}/sesion-historial")

        assert resp.status_code == 200
        data = resp.json()
        assert len(data["tandas"]) == 2
        assert data["tandas"][0]["respuesta"]["id"] == "r-1"
