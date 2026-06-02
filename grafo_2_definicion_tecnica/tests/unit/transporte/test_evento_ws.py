"""Tests for grafo_2.transporte.evento_ws."""
from __future__ import annotations

from datetime import UTC, datetime

import pytest

from grafo_2.transporte.evento_ws import (
    EventoWS,
    TipoEventoWS,
    build_evento,
    payload_gi_final_listo,
    payload_grafo_completado,
    payload_grafo_error,
    payload_respuesta_duplicada_ignorada,
    payload_worker_aporte,
)


class TestTipoEventoWS:
    def test_all_values_are_strings(self) -> None:
        for member in TipoEventoWS:
            assert isinstance(member.value, str)

    def test_expected_members_exist(self) -> None:
        expected = {
            "GRAFO_INICIADO", "WORKER_APORTE", "INTERRUPT_HITL",
            "GI_FINAL_LISTO", "GRAFO_COMPLETADO", "GRAFO_ERROR",
        }
        actual = {m.value for m in TipoEventoWS}
        assert expected.issubset(actual)


class TestEventoWS:
    def test_build_basic_event(self) -> None:
        ev = EventoWS(tipo_evento=TipoEventoWS.GRAFO_INICIADO, feature_id="feat-x")
        assert ev.tipo_evento == TipoEventoWS.GRAFO_INICIADO
        assert ev.feature_id == "feat-x"
        assert ev.payload == {}

    def test_timestamp_defaults_to_utc(self) -> None:
        ev = EventoWS(tipo_evento=TipoEventoWS.GRAFO_INICIADO, feature_id="feat-x")
        assert ev.timestamp.tzinfo is not None

    def test_to_json_returns_string(self) -> None:
        ev = EventoWS(tipo_evento=TipoEventoWS.GRAFO_INICIADO, feature_id="feat-x")
        j = ev.to_json()
        assert isinstance(j, str)
        assert "GRAFO_INICIADO" in j

    def test_to_dict_returns_dict(self) -> None:
        ev = EventoWS(tipo_evento=TipoEventoWS.WORKER_APORTE, feature_id="feat-x", payload={"k": 1})
        d = ev.to_dict()
        assert isinstance(d, dict)
        assert d["feature_id"] == "feat-x"


class TestBuildEvento:
    def test_builds_evento_with_payload(self) -> None:
        ev = build_evento(TipoEventoWS.GRAFO_ERROR, "feat-1", {"error": "boom"})
        assert ev.tipo_evento == TipoEventoWS.GRAFO_ERROR
        assert ev.payload == {"error": "boom"}

    def test_builds_evento_with_empty_payload_if_none(self) -> None:
        ev = build_evento(TipoEventoWS.GRAFO_INICIADO, "feat-1")
        assert ev.payload == {}


class TestPayloadHelpers:
    def test_payload_grafo_error(self) -> None:
        p = payload_grafo_error("nodo_x", "error msg", 3)
        assert p["nodo"] == "nodo_x"
        assert p["error"] == "error msg"
        assert p["reintentos"] == 3
        assert "mensaje" in p

    def test_payload_worker_aporte_defaults(self) -> None:
        p = payload_worker_aporte("SUB_ARQUITECTO", 1, "análisis")
        assert p["subagente"] == "SUB_ARQUITECTO"
        assert p["ronda"] == 1
        assert p["itemsNuevos"] == []
        assert p["itemsCerrados"] == []

    def test_payload_worker_aporte_with_items(self) -> None:
        p = payload_worker_aporte(
            "SUB_DATOS", 2, "análisis",
            items_nuevos=["item1"],
            items_cerrados=["item_old"],
        )
        assert p["itemsNuevos"] == ["item1"]
        assert p["itemsCerrados"] == ["item_old"]

    def test_payload_gi_final_listo(self) -> None:
        p = payload_gi_final_listo("art-1", "int-1")
        assert p["gi_artefacto_id"] == "art-1"
        assert p["interrupt_id"] == "int-1"

    def test_payload_grafo_completado(self) -> None:
        p = payload_grafo_completado()
        assert "estado_siguiente" in p
        assert p["estado_siguiente"] == "REQ_TECNICOS_APROBADOS"

    def test_payload_respuesta_duplicada_ignorada(self) -> None:
        p = payload_respuesta_duplicada_ignorada("int-999")
        assert p["interrupt_id"] == "int-999"
        assert "mensaje" in p
