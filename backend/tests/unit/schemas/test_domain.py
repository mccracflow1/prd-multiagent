"""Tests for schemas/domain.py — schema validation."""
import pytest
from unittest.mock import patch
import uuid
from pydantic import ValidationError

with patch("backend.models.domain.Base"):
    with patch("backend.schemas.domain.AlcanceADR"):
        with patch("backend.schemas.domain.CapaADR"):
            with patch("backend.schemas.domain.EscenarioGherkin"):
                with patch("backend.schemas.domain.EstadoADR"):
                    with patch("backend.schemas.domain.EstadoFeedback"):
                        with patch("backend.schemas.domain.EstadoFlujoFeature"):
                            with patch("backend.schemas.domain.EstadoHU"):
                                with patch("backend.schemas.domain.EstadoInterruptHITL"):
                                    with patch("backend.schemas.domain.EstadoNFR"):
                                        with patch("backend.schemas.domain.EstadoPlan"):
                                            with patch("backend.schemas.domain.EstadoPRD"):
                                                with patch("backend.schemas.domain.EstadoSesion"):
                                                    with patch("backend.schemas.domain.EstadoTanda"):
                                                        with patch("backend.schemas.domain.RolUsuario"):
                                                            with patch("backend.schemas.domain.TipoADR"):
                                                                with patch("backend.schemas.domain.TipoArtefacto"):
                                                                    with patch("backend.schemas.domain.TipoInterruptHITL"):
                                                                        with patch("backend.schemas.domain.TipoNFR"):
                                                                            from backend.schemas.domain import (
                                                                                FeatureCreate,
                                                                                FeatureRead,
                                                                                IniciarGeneracionPRDRequest,
                                                                                _Base,
                                                                            )


class TestFeatureCreateSchema:
    def test_feature_create_requires_proyecto_id(self):
        with pytest.raises((TypeError, ValidationError)):
            FeatureCreate()

    def test_feature_create_accepts_valid_data(self):
        data = FeatureCreate(
            proyecto_id=uuid.uuid4(),
            titulo_idea="Test Feature",
            descripcion_idea="A test feature description",
        )
        assert data.titulo_idea == "Test Feature"
        assert data.descripcion_idea == "A test feature description"


class TestBaseSchema:
    def test_base_has_from_attributes_config(self):
        assert _Base.model_config["from_attributes"] is True


class TestIniciarGeneracionPRDRequest:
    def test_iniciar_generacion_prd_request_exists(self):
        from backend.schemas.domain import IniciarGeneracionPRDRequest
        assert IniciarGeneracionPRDRequest is not None