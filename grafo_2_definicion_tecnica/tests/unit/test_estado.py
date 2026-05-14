"""Tests for grafo_2.estado — Grafo2Estado TypedDict and estado_inicial."""
from __future__ import annotations

from grafo_2.estado import Grafo2Estado, estado_inicial


class TestEstadoInicial:
    def test_returns_dict_with_feature_id(self) -> None:
        estado = estado_inicial("feat-abc")
        assert estado["feature_id"] == "feat-abc"

    def test_proyecto_id_default_empty(self) -> None:
        estado = estado_inicial("feat-abc")
        assert estado["proyecto_id"] == ""

    def test_repo_url_none_by_default(self) -> None:
        estado = estado_inicial("feat-abc")
        assert estado["repo_url"] is None

    def test_repo_url_passed_through(self) -> None:
        estado = estado_inicial("feat-abc", repo_url="https://github.com/org/repo")
        assert estado["repo_url"] == "https://github.com/org/repo"

    def test_proyecto_id_passed_through(self) -> None:
        estado = estado_inicial("feat-abc", proyecto_id="proj-xyz")
        assert estado["proyecto_id"] == "proj-xyz"

    def test_initial_values_none_and_empty(self) -> None:
        estado = estado_inicial("feat-x")
        assert estado["gi_borrador"] is None
        assert estado["se_diag"] is None
        assert estado["se_comp"] is None
        assert estado["repo_context"] is None
        assert estado["sesion_id"] is None
        assert estado["interrupt_id_tanda"] is None
        assert estado["tanda_id"] is None
        assert estado["respuesta_lt"] is None
        assert estado["gi_final"] is None
        assert estado["gi_final_artefacto_id"] is None
        assert estado["interrupt_id_revision"] is None
        assert estado["ajustes_lt"] is None
        assert estado["error_mensaje"] is None

    def test_initial_lists_are_empty(self) -> None:
        estado = estado_inicial("feat-x")
        assert estado["adrs_contexto"] == []
        assert estado["plan_activacion"] == []
        assert estado["workers_activos"] == []
        assert estado["aportes_ronda"] == []
        assert estado["items_abiertos"] == []
        assert estado["items_cerrados"] == []
        assert estado["workers_con_items_abiertos"] == []
        assert estado["items_confirmados_lt"] == []
        assert estado["adrs_escritos"] == []
        assert estado["secciones_ajustadas"] == []

    def test_initial_counters(self) -> None:
        estado = estado_inicial("feat-x")
        assert estado["ronda_actual"] == 0
        assert estado["rondas_sin_progreso"] == 0
        assert estado["reintentos_llm"] == 0

    def test_initial_booleans(self) -> None:
        estado = estado_inicial("feat-x")
        assert estado["lt_conforme"] is False
        assert estado["lt_solicito_ajustes"] is False
        assert estado["completitud_alcanzada"] is False
        assert estado["gi_final_pendiente"] is False

    def test_initial_fase_actual(self) -> None:
        estado = estado_inicial("feat-x")
        assert estado["fase_actual"] == "INICIANDO"

    def test_initial_tipo_desarrollo(self) -> None:
        estado = estado_inicial("feat-x")
        assert estado["tipo_desarrollo"] == "GREENFIELD"

    def test_initial_dicts(self) -> None:
        estado = estado_inicial("feat-x")
        assert estado["contexto_acumulado"] == {}
        assert estado["preguntas_delegadas"] == {}

    def test_each_call_returns_independent_lists(self) -> None:
        """Verifica que las listas no son compartidas entre instancias."""
        e1 = estado_inicial("feat-1")
        e2 = estado_inicial("feat-2")
        e1["adrs_contexto"].append({"test": 1})
        assert e2["adrs_contexto"] == []
