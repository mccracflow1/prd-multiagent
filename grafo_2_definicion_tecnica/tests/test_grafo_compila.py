"""test_grafo_compila.py — Verifica que el grafo compila correctamente con InMemorySaver."""
import pytest
from langgraph.checkpoint.memory import InMemorySaver

from grafo_2.grafo import compile_graph


def test_compile_graph_no_raises():
    """El grafo debe compilar sin excepciones usando InMemorySaver."""
    checkpointer = InMemorySaver()
    grafo = compile_graph(checkpointer)
    assert grafo is not None


def test_compile_graph_tiene_nodos():
    """El grafo compilado debe exponer los nodos esperados."""
    checkpointer = InMemorySaver()
    grafo = compile_graph(checkpointer)
    nodos = grafo.get_graph().nodes
    nombres = set(nodos.keys())

    esperados = {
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
    assert esperados.issubset(nombres), f"Faltan nodos: {esperados - nombres}"
