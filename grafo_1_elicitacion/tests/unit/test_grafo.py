"""Unit tests for grafo_1.grafo — compile_graph and routing helpers."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from grafo_1.grafo import _routing_inicio, compile_graph


# ---------------------------------------------------------------------------
# _routing_inicio
# ---------------------------------------------------------------------------

class TestRoutingInicio:
    def test_error_state_routes_to_end(self):
        from langgraph.graph import END

        estado = {"feature_id": "f1", "fase_actual": "ERROR"}
        assert _routing_inicio(estado) == END

    def test_ok_state_routes_to_leer_adrs(self):
        estado = {"feature_id": "f1", "fase_actual": "ANALIZANDO"}
        assert _routing_inicio(estado) == "leer_adrs"

    def test_missing_fase_routes_to_leer_adrs(self):
        estado = {"feature_id": "f1"}
        assert _routing_inicio(estado) == "leer_adrs"


# ---------------------------------------------------------------------------
# compile_graph — structure tests
# ---------------------------------------------------------------------------

class TestCompileGraph:
    def _make_checkpointer(self):
        """Return an InMemorySaver — LangGraph validates checkpointer type strictly."""
        from langgraph.checkpoint.memory import MemorySaver
        return MemorySaver()

    def test_compile_returns_object(self):
        """compile_graph with a mock checkpointer should return a compiled graph."""
        ckpt = self._make_checkpointer()
        graph = compile_graph(ckpt)
        assert graph is not None

    def test_compiled_graph_has_invoke_or_ainvoke(self):
        ckpt = self._make_checkpointer()
        graph = compile_graph(ckpt)
        assert hasattr(graph, "ainvoke") or hasattr(graph, "invoke")

    def test_compiled_graph_has_astream_events(self):
        ckpt = self._make_checkpointer()
        graph = compile_graph(ckpt)
        assert hasattr(graph, "astream_events")

    def test_all_nodes_registered(self):
        """All 10 expected node names should be present in the compiled graph."""
        ckpt = self._make_checkpointer()
        graph = compile_graph(ckpt)

        expected_nodes = {
            "leer_contexto_inicial",
            "leer_adrs",
            "evaluar_alcance",
            "ejecutar_workers_paralelo",
            "persistir_contexto",
            "sub_critico",
            "persistir_tanda",
            "revisar_elicitacion",
            "consolidar_gi",
            "señalizar_completado",
        }

        # CompiledGraph exposes nodes via .nodes or ._graph.nodes or get_graph()
        try:
            graph_repr = graph.get_graph()
            node_ids = set(graph_repr.nodes.keys())
        except Exception:
            # Fallback: check string repr contains node names
            node_ids = set()
            repr_str = repr(graph) + str(dir(graph))
            for name in expected_nodes:
                if name in repr_str:
                    node_ids.add(name)

        for node in expected_nodes:
            assert node in node_ids, f"Node '{node}' not found in compiled graph"

    def test_different_checkpointers_produce_different_graphs(self):
        """Two calls with different checkpointers should produce independent graphs."""
        ckpt1 = self._make_checkpointer()
        ckpt2 = self._make_checkpointer()
        g1 = compile_graph(ckpt1)
        g2 = compile_graph(ckpt2)
        assert g1 is not g2
