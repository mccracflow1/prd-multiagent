"""Tests for grafo_3.transporte.evento_ws."""
from __future__ import annotations

import pytest
import json
from datetime import datetime


def test_tipo_evento_ws_values():
    """TipoEventoWS has expected string values."""
    from grafo_3.transporte.evento_ws import TipoEventoWS

    assert TipoEventoWS.GRAFO_INICIADO == "GRAFO_INICIADO"
    assert TipoEventoWS.GRAFO_COMPLETADO == "GRAFO_COMPLETADO"
    assert TipoEventoWS.GRAFO_ERROR == "GRAFO_ERROR"
    assert TipoEventoWS.ANALIZANDO == "ANALIZANDO"
    assert TipoEventoWS.HU_APROBADAS == "HU_APROBADAS"
    assert TipoEventoWS.PLAN_APROBADO == "PLAN_APROBADO"
    assert TipoEventoWS.PLAN_RECHAZADO == "PLAN_RECHAZADO"
    assert TipoEventoWS.HU_REVISION_INTERRUPT == "HU_REVISION_INTERRUPT"
    assert TipoEventoWS.PLAN_REVISION_INTERRUPT == "PLAN_REVISION_INTERRUPT"
    assert TipoEventoWS.RESPUESTA_DUPLICADA_IGNORADA == "RESPUESTA_DUPLICADA_IGNORADA"
    assert TipoEventoWS.INTERRUPT_HITL == "INTERRUPT_HITL"


def test_build_evento_default_payload():
    """build_evento creates EventoWS with empty payload by default."""
    from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento

    ev = build_evento(tipo=TipoEventoWS.GRAFO_INICIADO, feature_id="feat-1")
    assert ev.tipo_evento == TipoEventoWS.GRAFO_INICIADO
    assert ev.feature_id == "feat-1"
    assert ev.payload == {}
    assert isinstance(ev.timestamp, datetime)


def test_build_evento_with_payload():
    """build_evento includes given payload."""
    from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento

    payload = {"nodo": "test", "valor": 42}
    ev = build_evento(tipo=TipoEventoWS.ANALIZANDO, feature_id="feat-2", payload=payload)
    assert ev.payload == payload


def test_evento_ws_to_json():
    """EventoWS.to_json() returns valid JSON string."""
    from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento

    ev = build_evento(
        tipo=TipoEventoWS.HU_GENERADA,
        feature_id="feat-3",
        payload={"hu_id": "hu-1"},
    )
    raw = ev.to_json()
    parsed = json.loads(raw)
    assert parsed["tipo_evento"] == "HU_GENERADA"
    assert parsed["feature_id"] == "feat-3"
    assert parsed["payload"]["hu_id"] == "hu-1"


def test_evento_ws_to_dict():
    """EventoWS.to_dict() returns a dictionary."""
    from grafo_3.transporte.evento_ws import TipoEventoWS, build_evento

    ev = build_evento(tipo=TipoEventoWS.RONDA_INICIADA, feature_id="feat-4")
    d = ev.to_dict()
    assert isinstance(d, dict)
    assert d["tipo_evento"] == "RONDA_INICIADA"


def test_payload_grafo_error():
    """payload_grafo_error returns correct dict."""
    from grafo_3.transporte.evento_ws import payload_grafo_error

    p = payload_grafo_error("nodo_test", "algo falló", 2)
    assert p["nodo"] == "nodo_test"
    assert p["error"] == "algo falló"
    assert p["reintentos"] == 2
    assert "mensaje" in p


def test_payload_grafo_completado():
    """payload_grafo_completado returns expected dict."""
    from grafo_3.transporte.evento_ws import payload_grafo_completado

    p = payload_grafo_completado()
    assert p["estado_siguiente"] == "HU_APROBADAS"
    assert "mensaje" in p
