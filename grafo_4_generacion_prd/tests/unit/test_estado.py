"""Unit tests for grafo_4.estado."""
from __future__ import annotations


class TestEstadoInicial:
    def test_required_keys(self):
        from grafo_4.estado import estado_inicial
        e = estado_inicial(prd_id="prd-1", feature_id="feat-1", hu_ids=["hu-1"])
        assert e["prd_id"] == "prd-1"
        assert e["feature_id"] == "feat-1"
        assert e["hu_ids_seleccionadas"] == ["hu-1"]
        assert e["fase_actual"] == "INICIANDO"

    def test_defaults(self):
        from grafo_4.estado import estado_inicial
        e = estado_inicial(prd_id="p", feature_id="f", hu_ids=[])
        assert e["hus_seleccionadas"] == []
        assert e["adrs_contexto"] == []
        assert e["ronda_generacion"] == 0
        assert e["lt_aprobo_prd"] is False
        assert e["implementable"] is False
        assert e["prd_markdown"] is None
        assert e["proyecto_id"] == ""

    def test_proyecto_id_passed(self):
        from grafo_4.estado import estado_inicial
        e = estado_inicial(prd_id="p", feature_id="f", hu_ids=[], proyecto_id="proj-1")
        assert e["proyecto_id"] == "proj-1"

    def test_mapa_conflictos_initial_structure(self):
        from grafo_4.estado import estado_inicial
        e = estado_inicial(prd_id="p", feature_id="f", hu_ids=[])
        assert e["mapa_conflictos"] == {"detectados": [], "resueltos": []}

    def test_temp_fields_empty(self):
        from grafo_4.estado import estado_inicial
        e = estado_inicial(prd_id="p", feature_id="f", hu_ids=[])
        assert e["_secciones_nuevas"] == {}
        assert e["_mapa_conflictos_crudo"] == {}
