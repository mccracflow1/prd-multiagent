"""Unit tests for grafo_1.schemas."""
from __future__ import annotations

import pytest
from uuid import UUID

from grafo_1.schemas import (
    CasoDeUso,
    CriterioAceptacion,
    DependenciaExterna,
    EntidadDatos,
    FlujoUX,
    GiBorrador,
    ImpactoExistente,
    ReglaNegocio,
    RequirementSmell,
    RequisitoLegal,
    RespuestaHITLRequest,
    RespuestaHITLResponse,
    StakeholderIREB,
    TipoRespuestaHITL,
)


class TestTipoRespuestaHITL:
    def test_values(self):
        assert TipoRespuestaHITL.RESPUESTA_TANDA == "RESPUESTA_TANDA"
        assert TipoRespuestaHITL.CONFIRMAR_CIERRE == "CONFIRMAR_CIERRE"
        assert TipoRespuestaHITL.SOLICITAR_AJUSTES == "SOLICITAR_AJUSTES"


class TestRespuestaHITLRequest:
    def test_basic(self):
        uid = UUID("12345678-1234-5678-1234-567812345678")
        r = RespuestaHITLRequest(interrupt_id=uid, tipo=TipoRespuestaHITL.CONFIRMAR_CIERRE)
        assert r.interrupt_id == uid
        assert r.tipo == TipoRespuestaHITL.CONFIRMAR_CIERRE
        assert r.payload == {}

    def test_payload(self):
        uid = UUID("12345678-1234-5678-1234-567812345678")
        r = RespuestaHITLRequest(
            interrupt_id=uid,
            tipo=TipoRespuestaHITL.SOLICITAR_AJUSTES,
            payload={"ajustes": "más detalle"},
        )
        assert r.payload == {"ajustes": "más detalle"}


class TestRespuestaHITLResponse:
    def test_basic(self):
        uid = UUID("12345678-1234-5678-1234-567812345678")
        r = RespuestaHITLResponse(status="ACEPTADO", interrupt_id=uid, mensaje="ok")
        assert r.status == "ACEPTADO"


class TestGiBorrador:
    def test_minimal(self):
        gi = GiBorrador(featureId="feat-1")
        assert gi.featureId == "feat-1"
        assert gi.version == "BORRADOR"
        assert gi.reglasNegocio == []
        assert gi.casosDeUso == []
        assert gi.impacto.modulosAfectados == []

    def test_model_dump(self):
        gi = GiBorrador(featureId="feat-1")
        d = gi.model_dump()
        assert d["featureId"] == "feat-1"
        assert "reglasNegocio" in d

    def test_model_validate(self):
        gi = GiBorrador.model_validate({"featureId": "feat-2", "version": "BORRADOR"})
        assert gi.featureId == "feat-2"


class TestSubModels:
    def test_regla_negocio(self):
        r = ReglaNegocio(id="r1", descripcion="desc", condicion="cond", tipo="RESTRICCION")
        assert r.id == "r1"

    def test_caso_de_uso(self):
        c = CasoDeUso(id="c1", titulo="t", actor="PO", flujoNormal="fn")
        assert c.flujoAlternativo is None
        assert c.condicionesBorde == []

    def test_criterio_aceptacion(self):
        ca = CriterioAceptacion(id="ca1", descripcion="d", origenId="o1", moscow="MUST")
        assert ca.moscow == "MUST"

    def test_flujo_ux(self):
        f = FlujoUX(pantalla="S1")
        assert f.estadosUI == []
        assert f.accesibilidad is None

    def test_entidad_datos(self):
        e = EntidadDatos(nombre="User", accion="NUEVA", owner="backend", cicloVida="ACTIVO", sensible=False)
        assert e.sensible is False

    def test_impacto_existente_defaults(self):
        i = ImpactoExistente()
        assert i.modulosAfectados == []
        assert i.superficieRegresion == ""

    def test_dependencia_externa(self):
        d = DependenciaExterna(sistema="Stripe", tipo="API", descripcion="pagos")
        assert d.tipo == "API"
