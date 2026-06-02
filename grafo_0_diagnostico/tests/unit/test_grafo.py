"""Tests unitarios para grafo_0.grafo (compile_graph y routing helpers)."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from grafo_0.grafo import _routing_validar_contenido, compile_graph


# ---------------------------------------------------------------------------
# _routing_validar_contenido
# ---------------------------------------------------------------------------


def test_routing_valida_true_retorna_analizar_idea() -> None:
    assert _routing_validar_contenido({"contenido_valido": True}) == "analizar_idea"


def test_routing_valida_false_retorna_contenido_invalido() -> None:
    assert _routing_validar_contenido({"contenido_valido": False}) == "contenido_invalido"


def test_routing_valida_ausente_retorna_contenido_invalido() -> None:
    assert _routing_validar_contenido({}) == "contenido_invalido"


# ---------------------------------------------------------------------------
# compile_graph — wiring estructural
# ---------------------------------------------------------------------------


def test_compile_graph_retorna_objeto_compilado() -> None:
    """compile_graph acepta un checkpointer y retorna un grafo compilado."""
    mock_checkpointer = MagicMock()
    # Patch StateGraph.compile para no conectar a nada real
    with patch("grafo_0.grafo.StateGraph") as mock_sg:
        mock_builder = MagicMock()
        mock_sg.return_value = mock_builder
        mock_compiled = MagicMock()
        mock_builder.compile.return_value = mock_compiled

        result = compile_graph(mock_checkpointer)

    assert result is mock_compiled
    mock_builder.compile.assert_called_once_with(checkpointer=mock_checkpointer)


def test_compile_graph_agrega_nodos_esperados() -> None:
    """Verifica que todos los nodos del grafo son añadidos."""
    expected_nodes = {
        "leer_contexto", "leer_adrs", "leer_contexto_proyecto",
        "validar_contenido", "contenido_invalido", "terminar_sin_artefactos",
        "analizar_idea", "persistir_se_diag", "revisar_diagnostico",
        "aplicar_corr_diag", "elaborar_comprension", "persistir_se_comp",
        "revisar_comprension", "aplicar_corr_comp", "señalizar_elicitando",
    }

    added_nodes: set[str] = set()

    with patch("grafo_0.grafo.StateGraph") as mock_sg:
        mock_builder = MagicMock()
        mock_sg.return_value = mock_builder

        def capture_add_node(name: str, *args, **kwargs) -> None:
            added_nodes.add(name)

        mock_builder.add_node.side_effect = capture_add_node
        mock_builder.compile.return_value = MagicMock()

        compile_graph(MagicMock())

    assert expected_nodes <= added_nodes


def test_compile_graph_agrega_aristas_fijas() -> None:
    """Verifica que las aristas principales son registradas."""
    edges: list[tuple[str, str]] = []

    with patch("grafo_0.grafo.StateGraph") as mock_sg:
        mock_builder = MagicMock()
        mock_sg.return_value = mock_builder

        def capture_edge(src: str, dst: str) -> None:
            edges.append((src, dst))

        mock_builder.add_edge.side_effect = capture_edge
        mock_builder.compile.return_value = MagicMock()

        compile_graph(MagicMock())

    from langgraph.graph import END, START
    assert ("leer_contexto", "leer_adrs") in edges
    assert ("leer_adrs", "leer_contexto_proyecto") in edges
    assert ("leer_contexto_proyecto", "validar_contenido") in edges
    assert ("analizar_idea", "persistir_se_diag") in edges
    assert ("elaborar_comprension", "persistir_se_comp") in edges
    assert ("señalizar_elicitando", END) in edges
    assert (START, "leer_contexto") in edges
