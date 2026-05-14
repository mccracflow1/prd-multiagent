"""Unit tests for grafo_1.transporte.evento_ws."""
from __future__ import annotations

import pytest
from grafo_1.transporte.evento_ws import (
    EventoWS,
    TipoEventoWS,
    build_evento,
    payload_grafo_error,
    payload_interrupt_hitl,
    payload_ronda_iniciada,
    payload_worker_aporte,
    payload_worker_completado,
    payload_gi_borrador_listo,
    payload_gi_borrador_actualizado,
    payload_grafo_completado,
    payload_respuesta_duplicada_ignorada,
    payload_sub_critico_listo,
)


class TestTipoEventoWS:
    def test_values_are_strings(self):
        assert TipoEventoWS.GRAFO_INICIADO == "GRAFO_INICIADO"
        assert TipoEventoWS.GRAFO_ERROR == "GRAFO_ERROR"
        assert TipoEventoWS.INTERRUPT_HITL == "INTERRUPT_HITL"
        assert TipoEventoWS.GI_BORRADOR_LISTO == "GI_BORRADOR_LISTO"


class TestEventoWS:
    def test_build_evento_defaults(self):
        evento = build_evento(
            tipo=TipoEventoWS.GRAFO_INICIADO,
            feature_id="feat-1",
        )
        assert evento.tipo_evento == TipoEventoWS.GRAFO_INICIADO
        assert evento.feature_id == "feat-1"
        assert evento.payload == {}
        assert evento.timestamp is not None

    def test_build_evento_with_payload(self):
        evento = build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id="feat-2",
            payload={"nodo": "sub_critico"},
        )
        assert evento.payload == {"nodo": "sub_critico"}

    def test_to_json(self):
        evento = build_evento(TipoEventoWS.GRAFO_INICIADO, "feat-1")
        json_str = evento.to_json()
        assert "GRAFO_INICIADO" in json_str
        assert "feat-1" in json_str

    def test_to_dict(self):
        evento = build_evento(TipoEventoWS.GRAFO_ERROR, "feat-3", {"error": "boom"})
        d = evento.to_dict()
        assert d["tipo_evento"] == "GRAFO_ERROR"
        assert d["feature_id"] == "feat-3"
        assert d["payload"]["error"] == "boom"


class TestPayloadHelpers:
    def test_payload_grafo_error(self):
        p = payload_grafo_error("mi_nodo", "error msg", 3)
        assert p["nodo"] == "mi_nodo"
        assert p["error"] == "error msg"
        assert p["reintentos"] == 3
        assert "mensaje" in p

    def test_payload_ronda_iniciada(self):
        p = payload_ronda_iniciada(2, ["SUB_FUNCIONAL"])
        assert p["ronda"] == 2
        assert "SUB_FUNCIONAL" in p["workers_activos"]

    def test_payload_worker_completado(self):
        p = payload_worker_completado("SUB_UX", 1)
        assert p["worker"] == "SUB_UX"
        assert p["ronda"] == 1

    def test_payload_worker_aporte(self):
        p = payload_worker_aporte("SUB_DATOS", 1, "análisis", [])
        assert p["subagente"] == "SUB_DATOS"
        assert p["itemsNuevos"] == []
        assert p["itemsCerrados"] == []

    def test_payload_interrupt_hitl(self):
        p = payload_interrupt_hitl("int-1", "TANDA_PREGUNTAS", "ESPERANDO_RESPUESTA", {"x": 1})
        assert p["interrupt_id"] == "int-1"
        assert p["tipo"] == "TANDA_PREGUNTAS"

    def test_payload_gi_borrador_listo(self):
        p = payload_gi_borrador_listo("art-1", "int-1")
        assert p["gi_artefacto_id"] == "art-1"
        assert p["interrupt_id"] == "int-1"

    def test_payload_gi_borrador_actualizado(self):
        p = payload_gi_borrador_actualizado("art-2", "int-2")
        assert p["es_actualizacion"] is True

    def test_payload_grafo_completado(self):
        p = payload_grafo_completado()
        assert p["estado_siguiente"] == "GI_BORRADOR"

    def test_payload_respuesta_duplicada_ignorada(self):
        p = payload_respuesta_duplicada_ignorada("int-99")
        assert p["interrupt_id"] == "int-99"

    def test_payload_sub_critico_listo(self):
        p = payload_sub_critico_listo(3, 80, 2)
        assert p["ronda"] == 3
        assert p["completitud_pct"] == 80
        assert p["items_abiertos"] == 2
