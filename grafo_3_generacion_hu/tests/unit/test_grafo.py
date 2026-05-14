"""Unit tests for grafo_3.grafo — compile_graph and _routing_inicio."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# _routing_inicio
# ---------------------------------------------------------------------------

class TestRoutingInicio:
    def test_returns_leer_adrs_when_no_error(self):
        from grafo_3.grafo import _routing_inicio
        estado = {"fase_actual": "INICIADO"}
        assert _routing_inicio(estado) == "leer_adrs"

    def test_returns_end_when_error(self):
        from langgraph.graph import END
        from grafo_3.grafo import _routing_inicio
        estado = {"fase_actual": "ERROR"}
        assert _routing_inicio(estado) == END

    def test_returns_leer_adrs_when_fase_missing(self):
        from grafo_3.grafo import _routing_inicio
        estado: dict = {}
        assert _routing_inicio(estado) == "leer_adrs"


# ---------------------------------------------------------------------------
# compile_graph
# ---------------------------------------------------------------------------

class TestCompileGraph:
    def test_compile_graph_returns_compiled_graph(self):
        """compile_graph should return a compiled LangGraph object."""
        from langgraph.checkpoint.memory import MemorySaver
        from grafo_3.grafo import compile_graph

        checkpointer = MemorySaver()
        graph = compile_graph(checkpointer)
        # Compiled LangGraph graphs expose .invoke / .ainvoke
        assert hasattr(graph, "ainvoke") or hasattr(graph, "invoke")

    def test_compile_graph_has_expected_nodes(self):
        """Compiled graph should include all 10 nodes in the topology."""
        from langgraph.checkpoint.memory import MemorySaver
        from grafo_3.grafo import compile_graph

        checkpointer = MemorySaver()
        graph = compile_graph(checkpointer)
        # LangGraph compiled graphs expose graph.nodes or graph.get_graph().nodes
        inner = graph.get_graph()
        node_names = set(inner.nodes.keys())
        expected = {
            "leer_contexto_inicial",
            "leer_adrs",
            "generar_plan_hu",
            "persistir_plan",
            "revisar_plan",
            "ejecutar_workers_paralelo",
            "sub_critico",
            "persistir_hus",
            "revisar_hus",
            "señalizar_hu_aprobadas",
        }
        assert expected.issubset(node_names)
