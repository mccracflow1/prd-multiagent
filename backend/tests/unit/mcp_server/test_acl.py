"""Unit tests for backend.mcp_server.acl."""
from __future__ import annotations

import pytest

from backend.mcp_server.acl import (
    check_acl_adr,
    check_acl_artefacto,
    check_acl_interrupt,
)
from backend.models.domain import TipoADR, TipoArtefacto


# ─── check_acl_artefacto ─────────────────────────────────────────────────────

class TestCheckAclArtefacto:
    def test_grafo0_puede_escribir_se_diag(self):
        check_acl_artefacto("GRAFO_0", TipoArtefacto.SE_DIAG)

    def test_grafo0_puede_escribir_se_comp(self):
        check_acl_artefacto("GRAFO_0", TipoArtefacto.SE_COMP)

    def test_grafo0_puede_escribir_contexto(self):
        check_acl_artefacto("GRAFO_0", TipoArtefacto.CONTEXTO_SESION)

    def test_grafo0_no_puede_escribir_gi_borrador(self):
        with pytest.raises(ValueError, match="GRAFO_0"):
            check_acl_artefacto("GRAFO_0", TipoArtefacto.GI_BORRADOR)

    def test_grafo1_puede_escribir_gi_borrador(self):
        check_acl_artefacto("GRAFO_1", TipoArtefacto.GI_BORRADOR)

    def test_grafo1_puede_escribir_sesion_elicitacion(self):
        check_acl_artefacto("GRAFO_1", TipoArtefacto.SESION_ELICITACION)

    def test_grafo1_no_puede_escribir_gi_final(self):
        with pytest.raises(ValueError, match="GRAFO_1"):
            check_acl_artefacto("GRAFO_1", TipoArtefacto.GI_FINAL)

    def test_grafo2_puede_escribir_gi_final(self):
        check_acl_artefacto("GRAFO_2", TipoArtefacto.GI_FINAL)

    def test_grafo2_puede_escribir_contexto(self):
        check_acl_artefacto("GRAFO_2", TipoArtefacto.CONTEXTO_SESION)

    def test_grafo2_no_puede_escribir_prd(self):
        with pytest.raises(ValueError, match="GRAFO_2"):
            check_acl_artefacto("GRAFO_2", TipoArtefacto.PRD)

    def test_grafo3_puede_escribir_plan_desarrollo(self):
        check_acl_artefacto("GRAFO_3", TipoArtefacto.PLAN_DESARROLLO)

    def test_grafo3_puede_escribir_historia_usuario(self):
        check_acl_artefacto("GRAFO_3", TipoArtefacto.HISTORIA_USUARIO)

    def test_grafo4_puede_escribir_prd(self):
        check_acl_artefacto("GRAFO_4", TipoArtefacto.PRD)

    def test_grafo4_puede_escribir_contexto(self):
        check_acl_artefacto("GRAFO_4", TipoArtefacto.CONTEXTO_SESION)

    def test_grafo_desconocido_no_puede_escribir_nada(self):
        with pytest.raises(ValueError):
            check_acl_artefacto("GRAFO_X", TipoArtefacto.SE_DIAG)

    def test_error_message_includes_tipo(self):
        with pytest.raises(ValueError, match="SE_DIAG"):
            check_acl_artefacto("GRAFO_4", TipoArtefacto.SE_DIAG)


# ─── check_acl_adr ───────────────────────────────────────────────────────────

class TestCheckAclAdr:
    def test_grafo2_puede_escribir_adr_formal(self):
        check_acl_adr("GRAFO_2", TipoADR.FORMAL)

    def test_grafo2_puede_escribir_adr_decision(self):
        check_acl_adr("GRAFO_2", TipoADR.DECISION_IMPLEMENTACION)

    def test_grafo3_puede_escribir_adr_decision(self):
        check_acl_adr("GRAFO_3", TipoADR.DECISION_IMPLEMENTACION)

    def test_grafo4_puede_escribir_adr_decision(self):
        check_acl_adr("GRAFO_4", TipoADR.DECISION_IMPLEMENTACION)

    def test_grafo3_no_puede_escribir_adr_formal(self):
        with pytest.raises(ValueError, match="FORMAL"):
            check_acl_adr("GRAFO_3", TipoADR.FORMAL)

    def test_grafo4_no_puede_escribir_adr_formal(self):
        with pytest.raises(ValueError, match="FORMAL"):
            check_acl_adr("GRAFO_4", TipoADR.FORMAL)

    def test_grafo0_no_puede_escribir_adr(self):
        with pytest.raises(ValueError, match="GRAFO_0"):
            check_acl_adr("GRAFO_0", TipoADR.DECISION_IMPLEMENTACION)

    def test_grafo1_no_puede_escribir_adr(self):
        with pytest.raises(ValueError, match="GRAFO_1"):
            check_acl_adr("GRAFO_1", TipoADR.FORMAL)

    def test_grafo_desconocido_no_puede_escribir_adr(self):
        with pytest.raises(ValueError):
            check_acl_adr("GRAFO_X", TipoADR.DECISION_IMPLEMENTACION)


# ─── check_acl_interrupt ─────────────────────────────────────────────────────

class TestCheckAclInterrupt:
    @pytest.mark.parametrize("grafo_id", ["GRAFO_0", "GRAFO_1", "GRAFO_2", "GRAFO_3", "GRAFO_4"])
    def test_todos_los_grafos_conocidos_son_validos(self, grafo_id: str):
        check_acl_interrupt(grafo_id)  # should not raise

    def test_grafo_desconocido_falla(self):
        with pytest.raises(ValueError, match="GRAFO_X"):
            check_acl_interrupt("GRAFO_X")

    def test_error_message_includes_valores_validos(self):
        with pytest.raises(ValueError, match="GRAFO_0"):
            check_acl_interrupt("UNKNOWN")
