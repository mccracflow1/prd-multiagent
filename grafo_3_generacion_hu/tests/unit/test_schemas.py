"""Tests for grafo_3.schemas — Pydantic request/response models."""
from __future__ import annotations

import pytest
from uuid import UUID


def test_tipo_respuesta_hitl_values():
    """TipoRespuestaHITLGrafo3 has all expected enum values."""
    from grafo_3.schemas import TipoRespuestaHITLGrafo3

    assert TipoRespuestaHITLGrafo3.APROBAR_PLAN == "APROBAR_PLAN"
    assert TipoRespuestaHITLGrafo3.RECHAZAR_PLAN == "RECHAZAR_PLAN"
    assert TipoRespuestaHITLGrafo3.APROBAR_HUS == "APROBAR_HUS"
    assert TipoRespuestaHITLGrafo3.SOLICITAR_ITERACION == "SOLICITAR_ITERACION"


def test_respuesta_hitl_request_valid():
    """RespuestaHITLRequest parses correctly."""
    from grafo_3.schemas import RespuestaHITLRequest, TipoRespuestaHITLGrafo3

    uid = "12345678-1234-5678-1234-567812345678"
    req = RespuestaHITLRequest(
        interrupt_id=uid,
        tipo=TipoRespuestaHITLGrafo3.APROBAR_PLAN,
        payload={"key": "value"},
    )
    assert req.interrupt_id == UUID(uid)
    assert req.tipo == TipoRespuestaHITLGrafo3.APROBAR_PLAN
    assert req.payload == {"key": "value"}


def test_respuesta_hitl_request_default_payload():
    """payload defaults to empty dict when not provided."""
    from grafo_3.schemas import RespuestaHITLRequest, TipoRespuestaHITLGrafo3

    req = RespuestaHITLRequest(
        interrupt_id="12345678-1234-5678-1234-567812345678",
        tipo=TipoRespuestaHITLGrafo3.APROBAR_HUS,
    )
    assert req.payload == {}


def test_respuesta_hitl_response_model():
    """RespuestaHITLResponse has expected fields."""
    from grafo_3.schemas import RespuestaHITLResponse

    uid = "12345678-1234-5678-1234-567812345678"
    resp = RespuestaHITLResponse(
        status="ACEPTADO",
        interrupt_id=uid,
        mensaje="ok",
    )
    assert resp.status == "ACEPTADO"
    assert resp.interrupt_id == UUID(uid)
    assert resp.mensaje == "ok"


def test_lanzar_grafo3_request():
    """LanzarGrafo3Request parses feature_id and proyecto_id."""
    from grafo_3.schemas import LanzarGrafo3Request

    req = LanzarGrafo3Request(feature_id="feat-123", proyecto_id="proj-456")
    assert req.feature_id == "feat-123"
    assert req.proyecto_id == "proj-456"


def test_lanzar_grafo3_request_default_proyecto():
    """proyecto_id defaults to empty string."""
    from grafo_3.schemas import LanzarGrafo3Request

    req = LanzarGrafo3Request(feature_id="feat-abc")
    assert req.proyecto_id == ""


def test_lanzar_grafo3_response():
    """LanzarGrafo3Response parses status and feature_id."""
    from grafo_3.schemas import LanzarGrafo3Response

    resp = LanzarGrafo3Response(status="LANZADO", feature_id="feat-123")
    assert resp.status == "LANZADO"
    assert resp.feature_id == "feat-123"
    assert resp.mensaje == ""
