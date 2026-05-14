"""Tests for grafo_2.routers.hitl."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID

import pytest
from fastapi import BackgroundTasks
from fastapi.testclient import TestClient

from grafo_2.schemas import RespuestaHITLRequest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_body(
    interrupt_id: str = "11111111-1111-1111-1111-111111111111",
    tipo: str = "CONFIRMAR_CIERRE",
    payload: dict | None = None,
) -> RespuestaHITLRequest:
    return RespuestaHITLRequest(
        interrupt_id=UUID(interrupt_id),
        tipo=tipo,
        payload=payload or {},
    )


# ---------------------------------------------------------------------------
# Unit tests — call the endpoint function directly (no HTTP layer)
# ---------------------------------------------------------------------------

import grafo_2.routers.hitl as _hitl_mod


class TestResponderHitlNoInterruptActivo:
    async def test_returns_duplicado_ignorado_when_no_interrupt(self) -> None:
        body = _make_body()
        bg = BackgroundTasks()

        with patch.object(_hitl_mod, "leer_interrupt_activo", AsyncMock(return_value=None)), \
             patch.object(_hitl_mod, "ws_manager", AsyncMock()):
            resp = await _hitl_mod.responder_hitl("feat-x", body, bg)

        assert resp.status == "DUPLICADO_IGNORADO"

    async def test_returns_duplicado_ignorado_when_marcar_fails(self) -> None:
        body = _make_body()
        bg = BackgroundTasks()
        interrupt_activo = {"id": "aaa-bbb", "tipo": "GI_REVISION", "estado": "ESPERANDO_RESPUESTA"}

        with patch.object(_hitl_mod, "leer_interrupt_activo", AsyncMock(return_value=interrupt_activo)), \
             patch.object(_hitl_mod, "marcar_procesado", AsyncMock(return_value=False)), \
             patch.object(_hitl_mod, "ws_manager", AsyncMock()):
            resp = await _hitl_mod.responder_hitl("feat-x", body, bg)

        assert resp.status == "DUPLICADO_IGNORADO"

    async def test_returns_aceptado_and_schedules_background(self) -> None:
        body = _make_body()
        bg = BackgroundTasks()
        interrupt_activo = {"id": "aaa-bbb", "tipo": "GI_REVISION", "estado": "ESPERANDO_RESPUESTA"}

        with patch.object(_hitl_mod, "leer_interrupt_activo", AsyncMock(return_value=interrupt_activo)), \
             patch.object(_hitl_mod, "marcar_procesado", AsyncMock(return_value=True)), \
             patch.object(_hitl_mod, "reanudar_grafo_2", AsyncMock()), \
             patch.object(_hitl_mod, "ws_manager", AsyncMock()):
            resp = await _hitl_mod.responder_hitl("feat-x", body, bg)

        assert resp.status == "ACEPTADO"

    async def test_enriquece_payload_respuesta_tanda(self) -> None:
        """RESPUESTA_TANDA must enrich payload with preguntas_tanda + items_abiertos."""
        body = _make_body(tipo="RESPUESTA_TANDA", payload={"respuesta": "ok"})
        bg = BackgroundTasks()
        interrupt_activo = {
            "id": "aaa-bbb",
            "tipo": "TANDA_PREGUNTAS",
            "estado": "ESPERANDO_RESPUESTA",
            "payload": {"preguntas": ["p1"], "items_abiertos": ["i1"], "tanda_id": "t1"},
        }

        captured: list[dict] = []

        async def _fake_reanudar(feature_id, interrupt_id, respuesta):
            captured.append(respuesta)

        with patch.object(_hitl_mod, "leer_interrupt_activo", AsyncMock(return_value=interrupt_activo)), \
             patch.object(_hitl_mod, "marcar_procesado", AsyncMock(return_value=True)), \
             patch.object(_hitl_mod, "reanudar_grafo_2", _fake_reanudar), \
             patch.object(_hitl_mod, "ws_manager", AsyncMock()):
            resp = await _hitl_mod.responder_hitl("feat-x", body, bg)
            # Run the background task immediately so captured is populated
            await bg()

        assert resp.status == "ACEPTADO"
        assert captured[0]["payload"]["preguntas_tanda"] == ["p1"]


class TestObtenerInterruptActivo:
    async def test_returns_interrupt_when_exists(self) -> None:
        interrupt = {"id": "x", "tipo": "GI_REVISION"}
        with patch.object(_hitl_mod, "leer_interrupt_activo", AsyncMock(return_value=interrupt)):
            result = await _hitl_mod.obtener_interrupt_activo("feat-x")
        assert result == interrupt

    async def test_returns_empty_dict_when_none(self) -> None:
        with patch.object(_hitl_mod, "leer_interrupt_activo", AsyncMock(return_value=None)):
            result = await _hitl_mod.obtener_interrupt_activo("feat-x")
        assert result == {}


class TestObtenerGiFinal:
    async def test_returns_gi_when_exists(self) -> None:
        gi = {"featureId": "x"}
        with patch.object(_hitl_mod, "leer_gi_final", AsyncMock(return_value=gi)):
            result = await _hitl_mod.obtener_gi_final("feat-x")
        assert result == gi

    async def test_returns_empty_when_none(self) -> None:
        with patch.object(_hitl_mod, "leer_gi_final", AsyncMock(return_value=None)):
            result = await _hitl_mod.obtener_gi_final("feat-x")
        assert result == {}


class TestObtenerSesionHistorial:
    async def test_returns_empty_when_no_sesion(self) -> None:
        with patch.object(_hitl_mod, "leer_sesion_tecnica", AsyncMock(return_value=None)):
            result = await _hitl_mod.obtener_sesion_historial("feat-x")
        assert result == {"sesion": None, "tandas": []}

    async def test_returns_sesion_with_tandas(self) -> None:
        sesion = {"id": "s1"}
        tandas = [{"id": "t1", "numero_ronda": 1}]
        respuesta = {"respuesta": "ok"}

        with patch.object(_hitl_mod, "leer_sesion_tecnica", AsyncMock(return_value=sesion)), \
             patch.object(_hitl_mod, "leer_tandas_tecnicas", AsyncMock(return_value=tandas)), \
             patch.object(_hitl_mod, "leer_respuesta_tanda", AsyncMock(return_value=respuesta)):
            result = await _hitl_mod.obtener_sesion_historial("feat-x")

        assert result["sesion"] == sesion
        assert len(result["tandas"]) == 1
        assert result["tandas"][0]["respuesta"] == respuesta
