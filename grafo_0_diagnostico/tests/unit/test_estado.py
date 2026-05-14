"""Tests for grafo_0.estado — estado_inicial and Grafo0Estado."""
from __future__ import annotations

import pytest

from grafo_0.estado import Grafo0Estado, estado_inicial


def test_estado_inicial_defaults():
    """estado_inicial sets all required keys with correct defaults."""
    e = estado_inicial("feat-123")
    assert e["feature_id"] == "feat-123"
    assert e["proyecto_id"] == ""
    assert e["titulo_idea"] == ""
    assert e["descripcion_idea"] == ""
    assert e["lt_responsable_id"] == ""
    assert e["adrs_contexto"] == []
    assert e["features_existentes"] == []
    assert e["se_diag_previo"] is None
    assert e["se_comp_previo"] is None
    assert e["gi_previo"] is None
    assert e["componentes_proyecto"] == []
    assert e["contenido_valido"] is False
    assert e["intentos_contenido_invalido"] == 0
    assert e["se_diag"] is None
    assert e["interrupt_id_diag"] is None
    assert e["diagnostico_confirmado"] is False
    assert e["correcciones_diag"] is None
    assert e["titulo_idea_actualizado"] is None
    assert e["descripcion_idea_actualizada"] is None
    assert e["se_comp"] is None
    assert e["interrupt_id_comp"] is None
    assert e["comprension_aprobada"] is False
    assert e["correcciones_comp"] is None
    assert e["_respuesta_contenido_invalido"] is None
    assert e["fase_actual"] == "PRE_VALIDACION"
    assert e["error_mensaje"] is None
    assert e["reintentos_llm"] == 0


def test_estado_inicial_with_all_params():
    """estado_inicial forwards all keyword arguments."""
    e = estado_inicial(
        feature_id="f1",
        titulo_idea="Título",
        descripcion_idea="Descripción larga aquí",
        proyecto_id="proj-1",
        lt_responsable_id="lt-1",
    )
    assert e["feature_id"] == "f1"
    assert e["titulo_idea"] == "Título"
    assert e["descripcion_idea"] == "Descripción larga aquí"
    assert e["proyecto_id"] == "proj-1"
    assert e["lt_responsable_id"] == "lt-1"


def test_estado_inicial_is_typed_dict():
    """estado_inicial returns an instance compatible with Grafo0Estado."""
    e = estado_inicial("test-id")
    # TypedDict is a plain dict at runtime
    assert isinstance(e, dict)
