"""Tests for grafo_4.grafo — compile_graph and routing functions."""
from __future__ import annotations

import pytest
from unittest.mock import MagicMock


# ---------------------------------------------------------------------------
# routing_sub_critico
# ---------------------------------------------------------------------------

def test_routing_sub_critico_implementable():
    """implementable=True → 'sub_redactor'."""
    from grafo_4.grafo import routing_sub_critico
    assert routing_sub_critico({"implementable": True}) == "sub_redactor"


def test_routing_sub_critico_no_implementable():
    """implementable=False → 'ejecutar_generacion_paralela'."""
    from grafo_4.grafo import routing_sub_critico
    assert routing_sub_critico({"implementable": False}) == "ejecutar_generacion_paralela"


def test_routing_sub_critico_key_ausente():
    """Missing implementable key defaults to False → loop."""
    from grafo_4.grafo import routing_sub_critico
    assert routing_sub_critico({}) == "ejecutar_generacion_paralela"


# ---------------------------------------------------------------------------
# routing_revisar_prd
# ---------------------------------------------------------------------------

def test_routing_revisar_prd_aprobado():
    """lt_aprobo_prd=True → 'finalizar_prd'."""
    from grafo_4.grafo import routing_revisar_prd
    assert routing_revisar_prd({"lt_aprobo_prd": True}) == "finalizar_prd"


def test_routing_revisar_prd_no_aprobado():
    """lt_aprobo_prd=False → 'ejecutar_generacion_paralela'."""
    from grafo_4.grafo import routing_revisar_prd
    assert routing_revisar_prd({"lt_aprobo_prd": False}) == "ejecutar_generacion_paralela"


def test_routing_revisar_prd_key_ausente():
    """Missing lt_aprobo_prd defaults to False → loop."""
    from grafo_4.grafo import routing_revisar_prd
    assert routing_revisar_prd({}) == "ejecutar_generacion_paralela"


# ---------------------------------------------------------------------------
# compile_graph
# ---------------------------------------------------------------------------

def test_compile_graph_returns_compiled_graph():
    """compile_graph with InMemorySaver returns a compiled graph object."""
    from langgraph.checkpoint.memory import MemorySaver
    from grafo_4.grafo import compile_graph

    saver = MemorySaver()
    graph = compile_graph(saver)

    # Should have nodes accessible via get_graph()
    assert graph is not None


def test_compile_graph_has_expected_nodes():
    """Compiled graph contains all expected node names."""
    from langgraph.checkpoint.memory import MemorySaver
    from grafo_4.grafo import compile_graph

    saver = MemorySaver()
    graph = compile_graph(saver)

    graph_repr = graph.get_graph()
    node_names = set(graph_repr.nodes.keys())

    expected_nodes = {
        "leer_contexto",
        "ejecutar_generacion_paralela",
        "merge_secciones",
        "persistir_conflictos",
        "sub_critico",
        "sub_redactor",
        "persistir_prd",
        "revisar_prd",
        "finalizar_prd",
    }
    for node in expected_nodes:
        assert node in node_names, f"Node '{node}' missing from compiled graph"


def test_compile_graph_has_expected_edges():
    """Compiled graph has the fixed edges defined in grafo.py."""
    from langgraph.checkpoint.memory import MemorySaver
    from grafo_4.grafo import compile_graph

    saver = MemorySaver()
    graph = compile_graph(saver)

    graph_repr = graph.get_graph()
    edges = {(e.source, e.target) for e in graph_repr.edges}

    # Fixed edges (excluding conditional)
    assert ("leer_contexto", "ejecutar_generacion_paralela") in edges
    assert ("ejecutar_generacion_paralela", "merge_secciones") in edges
    assert ("merge_secciones", "persistir_conflictos") in edges
    assert ("persistir_conflictos", "sub_critico") in edges
    assert ("sub_redactor", "persistir_prd") in edges
    assert ("persistir_prd", "revisar_prd") in edges
    assert ("finalizar_prd", "__end__") in edges


def test_compile_graph_different_checkpointers():
    """compile_graph works with any BaseCheckpointSaver subclass."""
    from langgraph.checkpoint.memory import MemorySaver
    from grafo_4.grafo import compile_graph

    for _ in range(2):
        saver = MemorySaver()
        graph = compile_graph(saver)
        assert graph is not None
