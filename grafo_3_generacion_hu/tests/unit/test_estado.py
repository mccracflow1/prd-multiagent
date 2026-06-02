"""Tests for grafo_3.estado — Grafo3Estado TypedDict and estado_inicial."""
from __future__ import annotations

import pytest


def test_estado_inicial_required_fields():
    """estado_inicial fills all required fields."""
    from grafo_3.estado import estado_inicial

    est = estado_inicial(feature_id="feat-123", proyecto_id="proj-456")

    assert est["feature_id"] == "feat-123"
    assert est["proyecto_id"] == "proj-456"
    assert est["gi_final"] is None
    assert est["gi_borrador"] is None
    assert est["adrs_contexto"] == []
    assert est["plan_id"] is None
    assert est["plan_desarrollo"] is None
    assert est["total_hus_estimadas"] == 0
    assert est["workers_activos"] == []


def test_estado_inicial_hitl_plan_fields():
    """HITL plan fields start at correct defaults."""
    from grafo_3.estado import estado_inicial

    est = estado_inicial(feature_id="feat-abc")

    assert est["interrupt_id_plan"] is None
    assert est["po_aprobo_plan"] is False
    assert est["po_rechazo_plan"] is False
    assert est["ajustes_plan_po"] is None


def test_estado_inicial_hus_fields():
    """HU generation fields start at correct defaults."""
    from grafo_3.estado import estado_inicial

    est = estado_inicial(feature_id="feat-xyz")

    assert est["hus_generadas"] == []
    assert est["ronda_actual"] == 0
    assert est["aportes_ronda"] == []


def test_estado_inicial_sub_critico_fields():
    """Sub Crítico fields start at correct defaults."""
    from grafo_3.estado import estado_inicial

    est = estado_inicial(feature_id="feat-sc")

    assert est["items_abiertos"] == []
    assert est["items_cerrados"] == []
    assert est["workers_con_items_abiertos"] == []
    assert est["rondas_sin_progreso"] == 0
    assert est["completitud_alcanzada"] is False


def test_estado_inicial_hitl_hus_fields():
    """HITL HUs fields start at correct defaults."""
    from grafo_3.estado import estado_inicial

    est = estado_inicial(feature_id="feat-hus")

    assert est["interrupt_id_hus"] is None
    assert est["po_aprobo_hus"] is False
    assert est["po_solicito_iteracion"] is False
    assert est["hus_en_iteracion"] == []
    assert est["comentarios_po"] == {}


def test_estado_inicial_control_flow_fields():
    """Control flow fields start at correct defaults."""
    from grafo_3.estado import estado_inicial

    est = estado_inicial(feature_id="feat-ctrl")

    assert est["hu_aprobadas_pendiente"] is False
    assert est["fase_actual"] == "INICIANDO"
    assert est["error_mensaje"] is None
    assert est["reintentos_llm"] == 0


def test_estado_inicial_default_proyecto_id():
    """proyecto_id defaults to empty string when not provided."""
    from grafo_3.estado import estado_inicial

    est = estado_inicial(feature_id="feat-noproj")
    assert est["proyecto_id"] == ""
