"""Tests for grafo_2.grafo — compile_graph and _routing_inicio."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

import grafo_2.grafo as _mod


# ---------------------------------------------------------------------------
# _routing_inicio
# ---------------------------------------------------------------------------

class TestRoutingInicio:
    def test_routes_to_end_on_error(self) -> None:
        from langgraph.graph import END
        estado = {"fase_actual": "ERROR"}
        assert _mod._routing_inicio(estado) == END

    def test_routes_to_leer_adrs_on_ok(self) -> None:
        estado = {"fase_actual": "INICIANDO"}
        assert _mod._routing_inicio(estado) == "leer_adrs"

    def test_routes_to_leer_adrs_when_no_fase(self) -> None:
        estado = {}
        assert _mod._routing_inicio(estado) == "leer_adrs"


# ---------------------------------------------------------------------------
# compile_graph
# ---------------------------------------------------------------------------

def _make_compiled_graph() -> MagicMock:
    return MagicMock(name="compiled_graph")


def _make_builder() -> MagicMock:
    """Return a mock StateGraph builder whose compile() returns a fake graph."""
    compiled = _make_compiled_graph()
    builder = MagicMock(name="StateGraph_instance")
    builder.add_node = MagicMock()
    builder.add_edge = MagicMock()
    builder.add_conditional_edges = MagicMock()
    builder.compile = MagicMock(return_value=compiled)
    return builder, compiled


class TestCompileGraph:
    def test_returns_compiled_graph(self) -> None:
        builder, compiled = _make_builder()
        checkpointer = MagicMock(name="checkpointer")

        with patch("grafo_2.grafo.StateGraph", return_value=builder):
            result = _mod.compile_graph(checkpointer)

        assert result is compiled
        builder.compile.assert_called_once_with(checkpointer=checkpointer)

    def test_adds_all_ten_nodes(self) -> None:
        builder, _ = _make_builder()
        checkpointer = MagicMock()

        with patch("grafo_2.grafo.StateGraph", return_value=builder):
            _mod.compile_graph(checkpointer)

        node_names = [call.args[0] for call in builder.add_node.call_args_list]
        expected = {
            "leer_contexto_inicial",
            "leer_adrs",
            "evaluar_alcance",
            "ejecutar_workers_paralelo",
            "persistir_contexto_tecnico",
            "sub_critico",
            "persistir_tanda",
            "revisar_gi_final",
            "consolidar_gi_final",
            "señalizar_gi_final_pendiente",
        }
        assert expected == set(node_names)

    def test_adds_fixed_edges(self) -> None:
        builder, _ = _make_builder()
        checkpointer = MagicMock()

        with patch("grafo_2.grafo.StateGraph", return_value=builder):
            _mod.compile_graph(checkpointer)

        edge_pairs = [call.args for call in builder.add_edge.call_args_list]
        # START → leer_contexto_inicial
        from langgraph.graph import END, START
        assert (START, "leer_contexto_inicial") in edge_pairs
        # señalizar_gi_final_pendiente → END
        assert ("señalizar_gi_final_pendiente", END) in edge_pairs
        # leer_adrs → evaluar_alcance
        assert ("leer_adrs", "evaluar_alcance") in edge_pairs
        # evaluar_alcance → ejecutar_workers_paralelo
        assert ("evaluar_alcance", "ejecutar_workers_paralelo") in edge_pairs

    def test_adds_conditional_edges_for_routing_nodes(self) -> None:
        builder, _ = _make_builder()
        checkpointer = MagicMock()

        with patch("grafo_2.grafo.StateGraph", return_value=builder):
            _mod.compile_graph(checkpointer)

        cond_sources = [call.args[0] for call in builder.add_conditional_edges.call_args_list]
        assert "leer_contexto_inicial" in cond_sources
        assert "sub_critico" in cond_sources
        assert "revisar_gi_final" in cond_sources

    def test_compile_called_with_checkpointer(self) -> None:
        builder, _ = _make_builder()
        checkpointer = MagicMock(name="my_saver")

        with patch("grafo_2.grafo.StateGraph", return_value=builder):
            _mod.compile_graph(checkpointer)

        builder.compile.assert_called_once_with(checkpointer=checkpointer)

    def test_retry_policy_applied_to_llm_nodes(self) -> None:
        """Nodes that call LLMs are registered with a retry_policy kwarg."""
        builder, _ = _make_builder()
        checkpointer = MagicMock()

        with patch("grafo_2.grafo.StateGraph", return_value=builder), \
             patch("grafo_2.grafo.RetryPolicy") as mock_retry:
            mock_retry.return_value = MagicMock(name="_retry_3x")
            _mod.compile_graph(checkpointer)

        # RetryPolicy must be instantiated with max_attempts=3
        mock_retry.assert_called_once_with(max_attempts=3)

        # Nodes that received retry_policy kwarg
        nodes_with_retry = [
            call.args[0]
            for call in builder.add_node.call_args_list
            if "retry_policy" in call.kwargs
        ]
        assert "evaluar_alcance" in nodes_with_retry
        assert "ejecutar_workers_paralelo" in nodes_with_retry
        assert "persistir_contexto_tecnico" in nodes_with_retry
        assert "sub_critico" in nodes_with_retry
        assert "consolidar_gi_final" in nodes_with_retry

    def test_nodes_without_retry_policy(self) -> None:
        """Nodes that do not call LLMs should NOT have retry_policy."""
        builder, _ = _make_builder()
        checkpointer = MagicMock()

        with patch("grafo_2.grafo.StateGraph", return_value=builder):
            _mod.compile_graph(checkpointer)

        nodes_without_retry = [
            call.args[0]
            for call in builder.add_node.call_args_list
            if "retry_policy" not in call.kwargs
        ]
        assert "leer_contexto_inicial" in nodes_without_retry
        assert "leer_adrs" in nodes_without_retry
        assert "persistir_tanda" in nodes_without_retry
        assert "revisar_gi_final" in nodes_without_retry
        assert "señalizar_gi_final_pendiente" in nodes_without_retry
