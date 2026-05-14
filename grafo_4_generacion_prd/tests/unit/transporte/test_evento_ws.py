"""Unit tests for grafo_4.transporte.evento_ws."""
from __future__ import annotations


class TestTipoEventoWS:
    def test_str_values(self):
        from grafo_4.transporte.evento_ws import TipoEventoWS
        assert TipoEventoWS.GRAFO_INICIADO == "GRAFO_INICIADO"
        assert TipoEventoWS.GRAFO_ERROR == "GRAFO_ERROR"


class TestEventoWS:
    def test_build_evento(self):
        from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento
        ev = build_evento(TipoEventoWS.GRAFO_INICIADO, "prd-1", {"key": "val"})
        assert ev.tipo_evento == TipoEventoWS.GRAFO_INICIADO
        assert ev.prd_id == "prd-1"
        assert ev.payload["key"] == "val"

    def test_to_json_is_str(self):
        from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento
        ev = build_evento(TipoEventoWS.GRAFO_COMPLETADO, "prd-1")
        assert isinstance(ev.to_json(), str)

    def test_to_dict(self):
        from grafo_4.transporte.evento_ws import TipoEventoWS, build_evento
        ev = build_evento(TipoEventoWS.GRAFO_ERROR, "prd-1", {"error": "x"})
        d = ev.to_dict()
        assert d["prd_id"] == "prd-1"


class TestPayloadHelpers:
    def test_payload_grafo_error(self):
        from grafo_4.transporte.evento_ws import payload_grafo_error
        p = payload_grafo_error("nodo", "fail")
        assert p["nodo"] == "nodo"
        assert "error" in p

    def test_payload_grafo_completado(self):
        from grafo_4.transporte.evento_ws import payload_grafo_completado
        p = payload_grafo_completado("prd-1")
        assert p["prd_id"] == "prd-1"

    def test_payload_ronda_iniciada(self):
        from grafo_4.transporte.evento_ws import payload_ronda_iniciada
        p = payload_ronda_iniciada(2, ["W1", "W2"])
        assert p["ronda"] == 2
        assert "W1" in p["workers"]

    def test_payload_worker_completado(self):
        from grafo_4.transporte.evento_ws import payload_worker_completado
        p = payload_worker_completado("W1", 1)
        assert p["worker"] == "W1"

    def test_payload_conflictos(self):
        from grafo_4.transporte.evento_ws import payload_conflictos
        p = payload_conflictos([1, 2], [1])
        assert p["detectados"] == 2
        assert p["resueltos"] == 1
        assert p["pendientes"] == 1

    def test_payload_subcritico(self):
        from grafo_4.transporte.evento_ws import payload_subcritico
        p = payload_subcritico(True, [])
        assert p["implementable"] is True

    def test_payload_prd_revision(self):
        from grafo_4.transporte.evento_ws import payload_prd_revision
        p = payload_prd_revision("int-1", "# PRD", {"detectados": []})
        assert p["interrupt_id"] == "int-1"
        assert p["prd_markdown"] == "# PRD"
