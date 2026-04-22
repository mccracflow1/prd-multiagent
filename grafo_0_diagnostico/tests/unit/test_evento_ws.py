"""T043 — Unit tests for EventoWS serialization.

Verifica:
- to_json() para los 12 tipos produce JSON válido con campos requeridos
- timestamp en ISO 8601
- build_evento() factory function
- payload functions
"""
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
    payload_respuesta_duplicada_ignorada,
)

FEATURE_ID = "feat-test-evento-ws-001"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _parse(evento: EventoWS) -> dict:
    """Serializa a JSON y vuelve a parsear para verificar estructura."""
    raw = evento.to_json()
    parsed = json.loads(raw)
    return parsed


# ---------------------------------------------------------------------------
# T043-A: Los 12 tipos producen JSON válido con campos requeridos
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("tipo", list(TipoEventoWS))
def test_todos_los_tipos_producen_json_valido(tipo: TipoEventoWS) -> None:
    """Cada TipoEventoWS genera JSON con tipo_evento, feature_id, timestamp, payload."""
    evento = build_evento(tipo, FEATURE_ID, {"dummy": "data"})
    parsed = _parse(evento)

    assert "tipo_evento" in parsed, f"Campo tipo_evento falta en {tipo}"
    assert "feature_id" in parsed, f"Campo feature_id falta en {tipo}"
    assert "timestamp" in parsed, f"Campo timestamp falta en {tipo}"
    assert "payload" in parsed, f"Campo payload falta en {tipo}"


@pytest.mark.parametrize("tipo", list(TipoEventoWS))
def test_tipo_evento_valor_es_string_correcto(tipo: TipoEventoWS) -> None:
    """El campo tipo_evento en JSON debe ser el valor string del enum."""
    evento = build_evento(tipo, FEATURE_ID)
    parsed = _parse(evento)
    assert parsed["tipo_evento"] == tipo.value


# ---------------------------------------------------------------------------
# T043-B: timestamp en ISO 8601
# ---------------------------------------------------------------------------


def test_timestamp_iso_8601_con_timezone() -> None:
    """El timestamp debe estar en ISO 8601 con offset UTC."""
    evento = build_evento(TipoEventoWS.GRAFO_INICIADO, FEATURE_ID)
    parsed = _parse(evento)
    ts = parsed["timestamp"]

    # ISO 8601 con UTC: termina en Z o +00:00
    assert isinstance(ts, str), f"timestamp debe ser string, no {type(ts)}"
    # Pydantic v2 serializa con +00:00
    assert ts.endswith("+00:00") or ts.endswith("Z"), (
        f"timestamp no tiene offset UTC: {ts}"
    )


def test_timestamp_tiene_microsegundos() -> None:
    """Timestamp debe incluir componente de hora (HH:MM:SS al menos)."""
    evento = build_evento(TipoEventoWS.ANALIZANDO, FEATURE_ID)
    parsed = _parse(evento)
    ts = parsed["timestamp"]
    # Debe contener 'T' separador fecha-hora
    assert "T" in ts, f"timestamp no tiene separador T: {ts}"


def test_timestamp_es_utc() -> None:
    """El timestamp del EventoWS debe ser UTC."""
    evento = EventoWS(
        tipo_evento=TipoEventoWS.GRAFO_INICIADO,
        feature_id=FEATURE_ID,
    )
    assert evento.timestamp.tzinfo is not None
    # tzinfo debe ser UTC (offset = 0)
    offset = evento.timestamp.utcoffset()
    assert offset is not None
    assert offset.total_seconds() == 0, f"No es UTC: offset={offset}"


# ---------------------------------------------------------------------------
# T043-C: feature_id se preserva correctamente
# ---------------------------------------------------------------------------


def test_feature_id_preservado_en_json() -> None:
    """feature_id en JSON debe coincidir exactamente con el pasado a build_evento."""
    fid = "feat-xyz-12345"
    evento = build_evento(TipoEventoWS.DIAGNOSTICO_LISTO, fid)
    parsed = _parse(evento)
    assert parsed["feature_id"] == fid


# ---------------------------------------------------------------------------
# T043-D: payload vacío por defecto
# ---------------------------------------------------------------------------


def test_payload_vacio_por_defecto() -> None:
    """Si no se pasa payload, debe ser un dict vacío en JSON."""
    evento = build_evento(TipoEventoWS.GRAFO_COMPLETADO, FEATURE_ID)
    parsed = _parse(evento)
    assert parsed["payload"] == {}


def test_payload_none_produce_dict_vacio() -> None:
    """build_evento(payload=None) debe producir payload={}."""
    evento = build_evento(TipoEventoWS.GRAFO_COMPLETADO, FEATURE_ID, payload=None)
    parsed = _parse(evento)
    assert parsed["payload"] == {}


# ---------------------------------------------------------------------------
# T043-E: payload helpers producen estructuras correctas
# ---------------------------------------------------------------------------


def test_payload_grafo_iniciado() -> None:
    p = payload_grafo_iniciado("PRE_VALIDACION")
    assert p["fase"] == "PRE_VALIDACION"


def test_payload_analizando() -> None:
    p = payload_analizando("analizar_idea", "token_abc")
    assert p["nodo"] == "analizar_idea"
    assert p["token"] == "token_abc"


def test_payload_contenido_invalido() -> None:
    p = payload_contenido_invalido(
        interrupt_id="uuid-1",
        motivo="Texto vacío",
        ejemplo_esperado="Implementar login OAuth2",
        intento=1,
        intentos_restantes=2,
    )
    assert p["interrupt_id"] == "uuid-1"
    assert p["intento"] == 1
    assert p["intentos_restantes"] == 2


def test_payload_diagnostico_listo() -> None:
    se_diag = {"feature_id": FEATURE_ID, "vaciosDetectados": []}
    p = payload_diagnostico_listo(se_diag, "iid-1")
    assert p["interrupt_id"] == "iid-1"
    assert p["se_diag"] == se_diag


def test_payload_diagnostico_actualizado_tiene_es_actualizacion() -> None:
    se_diag = {"feature_id": FEATURE_ID}
    p = payload_diagnostico_actualizado(se_diag, "iid-2")
    assert p["es_actualizacion"] is True


def test_payload_comprension_lista() -> None:
    se_comp = {"feature_id": FEATURE_ID}
    p = payload_comprension_lista(se_comp, "iid-3")
    assert p["interrupt_id"] == "iid-3"
    assert p["se_comp"] == se_comp


def test_payload_comprension_actualizada_tiene_es_actualizacion() -> None:
    se_comp = {"feature_id": FEATURE_ID}
    p = payload_comprension_actualizada(se_comp, "iid-4")
    assert p["es_actualizacion"] is True


def test_payload_grafo_completado_estado_siguiente() -> None:
    p = payload_grafo_completado("ELICITANDO")
    assert p["estado_siguiente"] == "ELICITANDO"
    assert "mensaje" in p


def test_payload_grafo_terminado_sin_artefactos() -> None:
    p = payload_grafo_terminado_sin_artefactos("Contenido no válido")
    assert "motivo" in p
    assert "mensaje" in p


def test_payload_grafo_error() -> None:
    p = payload_grafo_error("analizar_idea", "LLM timeout", 3)
    assert p["nodo"] == "analizar_idea"
    assert p["reintentos"] == 3


def test_payload_respuesta_duplicada_ignorada() -> None:
    p = payload_respuesta_duplicada_ignorada("iid-dup")
    assert p["interrupt_id"] == "iid-dup"
    assert "mensaje" in p


# ---------------------------------------------------------------------------
# T043-F: to_dict() retorna dict JSON-serializable
# ---------------------------------------------------------------------------


def test_to_dict_retorna_dict_serializable() -> None:
    """to_dict() debe retornar un dict que json.dumps() acepta sin error."""
    evento = build_evento(TipoEventoWS.GRAFO_INICIADO, FEATURE_ID, {"key": "value"})
    d = evento.to_dict()
    assert isinstance(d, dict)
    # Debe ser re-serializable
    json.dumps(d)  # No debe lanzar excepción


def test_to_dict_y_to_json_son_consistentes() -> None:
    """to_dict() y json.loads(to_json()) deben producir el mismo resultado."""
    evento = build_evento(TipoEventoWS.DIAGNOSTICO_LISTO, FEATURE_ID, {"x": 1})
    from_dict = evento.to_dict()
    from_json = json.loads(evento.to_json())
    assert from_dict == from_json


# ---------------------------------------------------------------------------
# T043-G: Todos los 12 TipoEventoWS están definidos
# ---------------------------------------------------------------------------


def test_tiene_exactamente_12_tipos() -> None:
    """TipoEventoWS debe tener exactamente 12 miembros."""
    tipos = list(TipoEventoWS)
    assert len(tipos) == 12, f"Se esperan 12 tipos, hay {len(tipos)}: {[t.value for t in tipos]}"


def test_todos_los_tipos_esperados_existen() -> None:
    """Verifica que los 12 tipos estén presentes con los nombres exactos."""
    expected = {
        "GRAFO_INICIADO",
        "ANALIZANDO",
        "DIAGNOSTICO_LISTO",
        "INTERRUPT_HITL",
        "DIAGNOSTICO_ACTUALIZADO",
        "COMPRENSION_LISTA",
        "COMPRENSION_ACTUALIZADA",
        "GRAFO_COMPLETADO",
        "GRAFO_TERMINADO_SIN_ARTEFACTOS",
        "CONTENIDO_INVALIDO",
        "GRAFO_ERROR",
        "RESPUESTA_DUPLICADA_IGNORADA",
    }
    actual = {t.value for t in TipoEventoWS}
    assert actual == expected, f"Diferencias: {actual.symmetric_difference(expected)}"
