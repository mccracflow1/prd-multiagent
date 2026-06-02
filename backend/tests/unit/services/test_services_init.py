"""Tests for services/__init__.py re-exports."""
import pytest
from unittest.mock import patch


class TestServicesExports:
    def test_crud_base_exported(self):
        from backend.services import CRUDBase
        assert CRUDBase is not None

    def test_proyecto_service_exported(self):
        from backend.services import ProyectoService, proyecto_service
        assert ProyectoService is not None
        assert proyecto_service is not None

    def test_feature_service_exported(self):
        from backend.services import FeatureService, feature_service
        assert FeatureService is not None
        assert feature_service is not None

    def test_usuario_service_exported(self):
        from backend.services import UsuarioService, usuario_service

    def test_interrupt_hitl_service_exported(self):
        from backend.services import InterruptHITLService, interrupt_service
        assert InterruptHITLService is not None
        assert interrupt_service is not None

    def test_sesion_service_exported(self):
        from backend.services import SesionElicitacionService, sesion_service
        assert SesionElicitacionService is not None
        assert sesion_service is not None

    def test_tanda_service_exported(self):
        from backend.services import TandaPreguntasService, tanda_service
        assert TandaPreguntasService is not None
        assert tanda_service is not None

    def test_respuesta_service_exported(self):
        from backend.services import RespuestaHumanoService, respuesta_service

    def test_componente_service_exported(self):
        from backend.services import ComponenteTecnicoService, componente_service

    def test_tecnologia_service_exported(self):
        from backend.services import TecnologiaService, tecnologia_service

    def test_adr_service_exported(self):
        from backend.services import ADRService, adr_service

    def test_nfr_service_exported(self):
        from backend.services import NFRService, nfr_service

    def test_artefacto_service_exported(self):
        from backend.services import ArtefactoMemoriaService, artefacto_service

    def test_plan_service_exported(self):
        from backend.services import PlanDesarrolloService, plan_service

    def test_historia_service_exported(self):
        from backend.services import HistoriaUsuarioService, historia_service

    def test_criterio_service_exported(self):
        from backend.services import CriterioGherkinService, criterio_service

    def test_prd_service_exported(self):
        from backend.services import PRDService, prd_service