"""Unit tests for grafo_4.schemas."""
from __future__ import annotations

import pytest


class TestLanzarPRDRequest:
    def test_valid(self):
        from grafo_4.schemas import LanzarPRDRequest
        r = LanzarPRDRequest(feature_id="f", proyecto_id="p", hu_ids=["hu-1"])
        assert r.feature_id == "f"
        assert r.hu_ids == ["hu-1"]

    def test_empty_hu_ids_rejected(self):
        from pydantic import ValidationError
        from grafo_4.schemas import LanzarPRDRequest
        with pytest.raises(ValidationError):
            LanzarPRDRequest(feature_id="f", proyecto_id="p", hu_ids=[])


class TestHITLPRDRequest:
    def test_valid_aprobado(self):
        from grafo_4.schemas import HITLPRDRequest
        r = HITLPRDRequest(interrupt_id="int-1", tipo="APROBADO", payload={})
        assert r.tipo == "APROBADO"

    def test_invalid_tipo_rejected(self):
        from pydantic import ValidationError
        from grafo_4.schemas import HITLPRDRequest
        with pytest.raises(ValidationError):
            HITLPRDRequest(interrupt_id="int-1", tipo="DESCONOCIDO", payload={})


class TestLanzarPRDResponse:
    def test_defaults(self):
        from grafo_4.schemas import LanzarPRDResponse
        r = LanzarPRDResponse(prd_id="prd-1")
        assert r.status == "LANZADO"


class TestHITLPRDResponse:
    def test_valid(self):
        from grafo_4.schemas import HITLPRDResponse
        r = HITLPRDResponse(status="ACEPTADO", interrupt_id="int-1", mensaje="ok")
        assert r.status == "ACEPTADO"
