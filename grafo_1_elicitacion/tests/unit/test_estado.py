"""Unit tests for grafo_1.estado."""
from __future__ import annotations

import pytest

from grafo_1.estado import Grafo1Estado, estado_inicial


def test_estado_inicial_defaults():
    estado = estado_inicial("feat-123")
    assert estado["feature_id"] == "feat-123"
    assert estado["proyecto_id"] == ""
    assert estado["se_diag"] is None
    assert estado["se_comp"] is None
    assert estado["adrs_contexto"] == []
    assert estado["plan_activacion"] == []
    assert estado["workers_activos"] == []
    assert estado["sesion_id"] is None
    assert estado["ronda_actual"] == 0
    assert estado["contexto_acumulado"] == {}
    assert estado["aportes_ronda"] == []
    assert estado["items_abiertos"] == []
    assert estado["items_cerrados"] == []
    assert estado["workers_con_items_abiertos"] == []
    assert estado["rondas_sin_progreso"] == 0
    assert estado["preguntas_delegadas"] == {}
    assert estado["interrupt_id_tanda"] is None
    assert estado["tanda_id"] is None
    assert estado["respuesta_po"] is None
    assert estado["gi_borrador"] is None
    assert estado["gi_artefacto_id"] is None
    assert estado["completitud_alcanzada"] is False
    assert estado["po_confirmo_cierre"] is False
    assert estado["po_solicito_ajustes"] is False
    assert estado["ajustes_po"] is None
    assert estado["fase_actual"] == "INICIANDO"
    assert estado["error_mensaje"] is None
    assert estado["reintentos_llm"] == 0


def test_estado_inicial_proyecto_id():
    estado = estado_inicial("feat-abc", proyecto_id="proj-xyz")
    assert estado["proyecto_id"] == "proj-xyz"


def test_estado_inicial_is_typed_dict():
    estado = estado_inicial("feat-1")
    # TypedDicts are just dicts at runtime
    assert isinstance(estado, dict)
