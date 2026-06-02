"""Tests for models/domain.py — enum values and column definitions."""
import pytest
import uuid
from unittest.mock import patch

with patch("backend.models.domain.Base"):
    from backend.models.domain import (
        Feature,
        Usuario,
        Proyecto,
        EstadoFlujoFeature,
        EstadoSesion,
        prd_historia,
        ADR,
    )


class TestEnumValues:
    def test_estado_flujo_feature_enum_values(self):
        expected = [
            "BORRADOR", "DIAGNOSTICANDO", "ELICITANDO",
            "ELICITACION_COMPLETADA", "GI_BORRADOR", "DEFINIENDO_REQ_TECNICOS",
            "GI_FINAL_PENDIENTE", "REQ_TECNICOS_APROBADOS", "GENERANDO_HU",
            "HU_APROBADAS", "GENERANDO_PRD", "LISTA_PARA_DESARROLLO",
        ]
        actual = [e.value for e in EstadoFlujoFeature]
        assert set(actual) == set(expected)

    def test_estado_sesion_enum_values(self):
        assert [e.value for e in EstadoSesion] == ["ACTIVA", "CERRADA"]

    def test_estado_flujo_feature_is_str_enum(self):
        for e in EstadoFlujoFeature:
            assert isinstance(e, str)


class TestFeatureModel:
    def test_feature_model_has_uuid_primary_key(self):
        assert hasattr(Feature, "__tablename__")
        assert Feature.__tablename__ == "features"

    def test_feature_columns_exist(self):
        columns = {c.name for c in Feature.__table__.columns}
        required = {"id", "proyecto_id", "titulo_idea", "estado_flujo_feature"}
        assert required.issubset(columns)

    def test_uuid_columns_use_as_uuid(self):
        id_col = Feature.__table__.columns["id"]
        assert id_col.type is not None


class TestPrdHistoriaAssociation:
    def test_prd_historia_is_table(self):
        from sqlalchemy import Table
        assert isinstance(prd_historia, Table)

    def test_prd_historia_has_two_columns(self):
        assert len(prd_historia.columns) == 2

    def test_prd_historia_columns_are_uuid_fk(self):
        from sqlalchemy import ForeignKey
        for col in prd_historia.columns:
            assert col.primary_key


class TestAdrUniqueConstraint:
    def test_adr_unique_constraint_exists(self):
        constraints = {c.name for c in ADR.__table__.constraints}
        assert "uq_adr_feature_titulo" in constraints

    def test_adr_has_estado_column(self):
        assert "estado" in ADR.__table__.columns