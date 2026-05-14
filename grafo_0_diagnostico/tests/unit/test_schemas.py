"""Tests for grafo_0.schemas — Pydantic v2 models."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from grafo_0.schemas import (
    ConflictoADR,
    ContraccionDetectada,
    DependenciaConocida,
    EvaluacionAlcance,
    RespuestaHITLRequest,
    RespuestaHITLResponse,
    SeComp,
    SeDiag,
    SubfeatureSugerida,
    SupuestoImplicito,
    TipoDependencia,
    TipoRespuestaHITL,
    VacioDetectado,
)

FEATURE_ID = "550e8400-e29b-41d4-a716-446655440000"
INTERRUPT_UUID = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"


class TestVacioDetectado:
    def test_valid(self):
        v = VacioDetectado(area="Roles", descripcion="No se especifican roles de usuario")
        assert v.area == "Roles"

    def test_area_empty_raises(self):
        with pytest.raises(ValidationError):
            VacioDetectado(area="", descripcion="desc larga suficiente")

    def test_descripcion_too_short_raises(self):
        with pytest.raises(ValidationError):
            VacioDetectado(area="Roles", descripcion="x")


class TestSupuestoImplicito:
    def test_valid(self):
        s = SupuestoImplicito(supuesto="El usuario tiene cuenta", riesgo="Puede que no tenga acceso")
        assert s.supuesto == "El usuario tiene cuenta"


class TestContraccionDetectada:
    def test_valid(self):
        c = ContraccionDetectada(
            descripcion="Flujo duplicado detectado entre módulos",
            elementos="módulo A y módulo B",
        )
        assert c.descripcion == "Flujo duplicado detectado entre módulos"


class TestEvaluacionAlcance:
    def test_feature_type(self):
        e = EvaluacionAlcance(tipo="FEATURE", justificacion="Es una capacidad acotada del usuario")
        assert e.tipo == "FEATURE"
        assert e.recomendacion is None

    def test_epico_type(self):
        e = EvaluacionAlcance(
            tipo="EPICO",
            justificacion="Cubre múltiples flujos de usuario distintos",
            recomendacion="Descomponer en sub-features",
        )
        assert e.recomendacion == "Descomponer en sub-features"

    def test_invalid_tipo_raises(self):
        with pytest.raises(ValidationError):
            EvaluacionAlcance(tipo="INVALIDO", justificacion="x" * 15)


class TestConflictoADR:
    def test_valid(self):
        c = ConflictoADR(
            adr_referencia="ADR-001",
            tipo_conflicto="CONTRADICE",
            descripcion="La idea contradice la decisión de no usar GraphQL",
        )
        assert c.adr_referencia == "ADR-001"


class TestSubfeatureSugerida:
    def test_valid_minimal(self):
        s = SubfeatureSugerida(
            titulo="Permitir que el usuario registre su método de pago",
            descripcion="x" * 82,
            valorNegocio="y" * 32,
            criteriosAceptacion=["CA1", "CA2"],
        )
        assert len(s.criteriosAceptacion) == 2
        assert s.dependenciasInternas == []

    def test_titulo_too_short_raises(self):
        with pytest.raises(ValidationError):
            SubfeatureSugerida(
                titulo="abcd",
                descripcion="x" * 82,
                valorNegocio="y" * 32,
                criteriosAceptacion=["CA1", "CA2"],
            )


class TestSeDiag:
    def _make(self, feature_id=FEATURE_ID) -> SeDiag:
        return SeDiag(
            feature_id=feature_id,
            evaluacionAlcance=EvaluacionAlcance(
                tipo="FEATURE",
                justificacion="Capacidad acotada con valor directo para el usuario final",
            ),
        )

    def test_defaults(self):
        d = self._make()
        assert d.tipo_artefacto == "SE_DIAG"
        assert d.vaciosDetectados == []
        assert d.version == 1
        assert d.correccionesPO is None

    def test_model_dump(self):
        d = self._make()
        dd = d.model_dump()
        assert dd["tipo_artefacto"] == "SE_DIAG"
        assert dd["feature_id"] == FEATURE_ID

    def test_model_copy_update(self):
        d = self._make()
        d2 = d.model_copy(update={"version": 2, "feature_id": "new-id"})
        assert d2.version == 2
        assert d2.feature_id == "new-id"


class TestSeComp:
    def _make(self) -> SeComp:
        return SeComp(
            feature_id=FEATURE_ID,
            queSeVaAConstruir="Módulo de exportación de reportes de facturación PDF y CSV",
            objetivoNegocio="Reducir llamadas al call center por consultas de factura",
            valorEntregado="Cliente descarga facturas sin asistencia",
            alcance="Descarga PDF/CSV últimos 12 meses",
        )

    def test_defaults(self):
        s = self._make()
        assert s.tipo_artefacto == "SE_COMP"
        assert s.fueraDeAlcance is None
        assert s.dependenciasConocidas == []
        assert s.version == 1

    def test_queSeVaAConstruir_too_short_raises(self):
        with pytest.raises(ValidationError):
            SeComp(
                feature_id=FEATURE_ID,
                queSeVaAConstruir="short",
                objetivoNegocio="obj" * 8,
                valorEntregado="valor",
                alcance="alcance",
            )

    def test_model_copy_update_version(self):
        s = self._make()
        s2 = s.model_copy(update={"version": 3})
        assert s2.version == 3


class TestDependenciaConocida:
    def test_valid(self):
        d = DependenciaConocida(
            nombre="Billing API",
            tipo=TipoDependencia.SERVICIO,
            descripcion="API de facturación externa",
        )
        assert d.tipo == TipoDependencia.SERVICIO

    def test_invalid_tipo_raises(self):
        with pytest.raises(ValidationError):
            DependenciaConocida(nombre="x", tipo="INVALIDO", descripcion="desc larga")


class TestRespuestaHITLRequest:
    def test_valid(self):
        r = RespuestaHITLRequest(
            interrupt_id=INTERRUPT_UUID,
            tipo=TipoRespuestaHITL.CONFIRMACION,
        )
        assert r.tipo == TipoRespuestaHITL.CONFIRMACION
        assert r.payload == {}

    def test_invalid_uuid_length_raises(self):
        with pytest.raises(ValidationError):
            RespuestaHITLRequest(
                interrupt_id="too-short",
                tipo=TipoRespuestaHITL.CORRECCION,
            )


class TestRespuestaHITLResponse:
    def test_valid(self):
        r = RespuestaHITLResponse(
            status="ACEPTADO",
            interrupt_id=INTERRUPT_UUID,
            mensaje="OK",
        )
        assert r.status == "ACEPTADO"


class TestTipoRespuestaHITL:
    def test_all_values(self):
        assert TipoRespuestaHITL.CORRECCION == "CORRECCION"
        assert TipoRespuestaHITL.CONFIRMACION == "CONFIRMACION"
        assert TipoRespuestaHITL.APROBACION == "APROBACION"
        assert TipoRespuestaHITL.ABANDONO == "ABANDONO"
