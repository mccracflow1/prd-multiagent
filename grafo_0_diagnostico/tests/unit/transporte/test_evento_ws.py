"""Tests for grafo_0.transporte.evento_ws."""
from __future__ import annotations

import json

import pytest

from grafo_0.transporte.evento_ws import (
    EventoWS,
    TipoEventoWS,
    build_evento,
    payload_analizando,
    payload_comprension_actualizada,
    payload_comprension_lista,
    payload_contenido_invalido,
    payload_diagnostico_actualizado,
    payload_diagnostico_listo,
    payload_grafo_completado,
    payload_grafo_error,
    payload_grafo_iniciado,
    payload_grafo_terminado_sin_artefactos,
    payload_interrupt_hitl,
    payload_respuesta_duplicada_ignorada,
)

FEAT = "feat-001"
IID = "a1b2c3d4-0000-0000-0000-000000000001"


class TestTipoEventoWS:
    def test_all_types_are_str(self):
        for t in TipoEventoWS:
            assert isinstance(t.value, str)

    def test_twelve_types(self):
        assert len(TipoEventoWS) == 12


class TestEventoWS:
    def test_build_evento_defaults(self):
        e = build_evento(TipoEventoWS.GRAFO_INICIADO, FEAT)
        assert e.tipo_evento == TipoEventoWS.GRAFO_INICIADO
        assert e.feature_id == FEAT
        assert e.payload == {}
        assert e.timestamp is not None

    def test_build_evento_with_payload(self):
        e = build_evento(TipoEventoWS.ANALIZANDO, FEAT, {"token": "hola"})
        assert e.payload == {"token": "hola"}

    def test_to_json_is_valid_json(self):
        e = build_evento(TipoEventoWS.DIAGNOSTICO_LISTO, FEAT, {"x": 1})
        data = json.loads(e.to_json())
        assert data["tipo_evento"] == "DIAGNOSTICO_LISTO"
        assert data["feature_id"] == FEAT

    def test_to_dict(self):
        e = build_evento(TipoEventoWS.GRAFO_ERROR, FEAT, {"error": "oops"})
        d = e.to_dict()
        assert isinstance(d, dict)
        assert d["tipo_evento"] == "GRAFO_ERROR"


class TestPayloadHelpers:
    def test_grafo_iniciado(self):
        p = payload_grafo_iniciado("FASE_0")
        assert p == {"fase": "FASE_0"}

    def test_grafo_iniciado_default(self):
        p = payload_grafo_iniciado()
        assert p["fase"] == "PRE_VALIDACION"

    def test_analizando(self):
        p = payload_analizando("nodo_x", "token_abc")
        assert p == {"nodo": "nodo_x", "token": "token_abc"}

    def test_contenido_invalido(self):
        p = payload_contenido_invalido(IID, "motivo", "ejemplo", 1, 2)
        assert p["interrupt_id"] == IID
        assert p["intento"] == 1
        assert p["intentos_restantes"] == 2

    def test_diagnostico_listo(self):
        p = payload_diagnostico_listo({"key": "val"}, IID)
        assert p["interrupt_id"] == IID
        assert p["se_diag"] == {"key": "val"}

    def test_interrupt_hitl(self):
        p = payload_interrupt_hitl(IID, "DIAGNOSTICO_REVISION", "ESPERANDO_RESPUESTA", {})
        assert p["interrupt_id"] == IID
        assert p["tipo"] == "DIAGNOSTICO_REVISION"

    def test_diagnostico_actualizado(self):
        p = payload_diagnostico_actualizado({"k": 1}, IID)
        assert p["es_actualizacion"] is True

    def test_comprension_lista(self):
        p = payload_comprension_lista({"c": 2}, IID)
        assert p["se_comp"] == {"c": 2}

    def test_comprension_actualizada(self):
        p = payload_comprension_actualizada({"c": 3}, IID)
        assert p["es_actualizacion"] is True

    def test_grafo_completado(self):
        p = payload_grafo_completado()
        assert p["estado_siguiente"] == "ELICITANDO"
        assert "mensaje" in p

    def test_grafo_terminado_sin_artefactos(self):
        p = payload_grafo_terminado_sin_artefactos("ABANDONO_PO")
        assert p["motivo"] == "ABANDONO_PO"
        assert "mensaje" in p

    def test_grafo_error(self):
        p = payload_grafo_error("nodo_a", "error msg", 3)
        assert p["nodo"] == "nodo_a"
        assert p["error"] == "error msg"
        assert p["reintentos"] == 3

    def test_respuesta_duplicada_ignorada(self):
        p = payload_respuesta_duplicada_ignorada(IID)
        assert p["interrupt_id"] == IID
