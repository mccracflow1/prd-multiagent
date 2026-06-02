"""Tests for grafo_2.schemas — Pydantic models and TipoRespuestaHITL."""
from __future__ import annotations

import uuid

import pytest
from pydantic import ValidationError

from grafo_2.schemas import (
    LanzarGrafo2Request,
    LanzarGrafo2Response,
    RespuestaHITLRequest,
    RespuestaHITLResponse,
    TipoRespuestaHITL,
)


class TestTipoRespuestaHITL:
    def test_values(self) -> None:
        assert TipoRespuestaHITL.RESPUESTA_TANDA == "RESPUESTA_TANDA"
        assert TipoRespuestaHITL.CONFIRMAR_CIERRE == "CONFIRMAR_CIERRE"
        assert TipoRespuestaHITL.SOLICITAR_AJUSTES == "SOLICITAR_AJUSTES"

    def test_is_str(self) -> None:
        assert isinstance(TipoRespuestaHITL.RESPUESTA_TANDA, str)

    def test_all_members(self) -> None:
        members = {m.value for m in TipoRespuestaHITL}
        assert members == {"RESPUESTA_TANDA", "CONFIRMAR_CIERRE", "SOLICITAR_AJUSTES"}


class TestRespuestaHITLRequest:
    def test_valid_request(self) -> None:
        uid = uuid.uuid4()
        req = RespuestaHITLRequest(
            interrupt_id=uid,
            tipo=TipoRespuestaHITL.RESPUESTA_TANDA,
            payload={"key": "value"},
        )
        assert req.interrupt_id == uid
        assert req.tipo == TipoRespuestaHITL.RESPUESTA_TANDA
        assert req.payload == {"key": "value"}

    def test_payload_defaults_to_empty_dict(self) -> None:
        uid = uuid.uuid4()
        req = RespuestaHITLRequest(
            interrupt_id=uid,
            tipo=TipoRespuestaHITL.CONFIRMAR_CIERRE,
        )
        assert req.payload == {}

    def test_invalid_tipo_raises(self) -> None:
        with pytest.raises(ValidationError):
            RespuestaHITLRequest(
                interrupt_id=uuid.uuid4(),
                tipo="TIPO_INVALIDO",  # type: ignore[arg-type]
            )

    def test_invalid_uuid_raises(self) -> None:
        with pytest.raises(ValidationError):
            RespuestaHITLRequest(
                interrupt_id="not-a-uuid",  # type: ignore[arg-type]
                tipo=TipoRespuestaHITL.CONFIRMAR_CIERRE,
            )


class TestRespuestaHITLResponse:
    def test_valid_response(self) -> None:
        uid = uuid.uuid4()
        resp = RespuestaHITLResponse(status="ACEPTADO", interrupt_id=uid)
        assert resp.status == "ACEPTADO"
        assert resp.interrupt_id == uid
        assert resp.mensaje == ""

    def test_with_mensaje(self) -> None:
        uid = uuid.uuid4()
        resp = RespuestaHITLResponse(
            status="DUPLICADO_IGNORADO", interrupt_id=uid, mensaje="Ya procesado"
        )
        assert resp.mensaje == "Ya procesado"


class TestLanzarGrafo2Request:
    def test_minimal(self) -> None:
        req = LanzarGrafo2Request(feature_id="feat-123")
        assert req.feature_id == "feat-123"
        assert req.proyecto_id == ""
        assert req.repo_url is None

    def test_full(self) -> None:
        req = LanzarGrafo2Request(
            feature_id="feat-123",
            proyecto_id="proj-456",
            repo_url="https://github.com/org/repo",
        )
        assert req.repo_url == "https://github.com/org/repo"

    def test_missing_feature_id_raises(self) -> None:
        with pytest.raises(ValidationError):
            LanzarGrafo2Request()  # type: ignore[call-arg]


class TestLanzarGrafo2Response:
    def test_valid(self) -> None:
        resp = LanzarGrafo2Response(status="ACEPTADO", feature_id="feat-123")
        assert resp.status == "ACEPTADO"
        assert resp.mensaje == ""
