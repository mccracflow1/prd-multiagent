"""Unit tests for mcp/acl.py — ACL Matrix."""
import unittest

from backend.mcp_server.acl import (
    check_acl_adr,
    check_acl_artefacto,
    check_acl_interrupt,
)
from backend.models.domain import TipoADR, TipoArtefacto


class TestCheckAclArtefacto(unittest.TestCase):
    def test_check_acl_artefacto_grafo_0_escribe_diag(self):
        check_acl_artefacto("GRAFO_0", TipoArtefacto.SE_DIAG)

    def test_check_acl_artefacto_grafo_0_escribe_gi_borrador(self):
        with self.assertRaises(ValueError):
            check_acl_artefacto("GRAFO_0", TipoArtefacto.GI_BORRADOR)

    def test_check_acl_artefacto_grafo_1_escribe_gi_borrador(self):
        check_acl_artefacto("GRAFO_1", TipoArtefacto.GI_BORRADOR)

    def test_check_acl_artefacto_grafo_1_escribe_se_diag(self):
        with self.assertRaises(ValueError):
            check_acl_artefacto("GRAFO_1", TipoArtefacto.SE_DIAG)

    def test_check_acl_artefacto_grafo_2_escribe_gi_final(self):
        check_acl_artefacto("GRAFO_2", TipoArtefacto.GI_FINAL)

    def test_check_acl_artefacto_grafo_2_escribe_plan_desarrollo(self):
        with self.assertRaises(ValueError):
            check_acl_artefacto("GRAFO_2", TipoArtefacto.PLAN_DESARROLLO)

    def test_check_acl_artefacto_grafo_3_escribe_plan_desarrollo(self):
        check_acl_artefacto("GRAFO_3", TipoArtefacto.PLAN_DESARROLLO)

    def test_check_acl_artefacto_grafo_3_escribe_gi_final(self):
        with self.assertRaises(ValueError):
            check_acl_artefacto("GRAFO_3", TipoArtefacto.GI_FINAL)

    def test_check_acl_artefacto_grafo_4_escribe_prd(self):
        check_acl_artefacto("GRAFO_4", TipoArtefacto.PRD)

    def test_check_acl_artefacto_grafo_4_escribe_se_diag(self):
        with self.assertRaises(ValueError):
            check_acl_artefacto("GRAFO_4", TipoArtefacto.SE_DIAG)

    def test_check_acl_artefacto_grafo_desconocido(self):
        with self.assertRaises(ValueError):
            check_acl_artefacto("GRAFO_DESCONOCIDO", TipoArtefacto.SE_DIAG)


class TestCheckAclAdr(unittest.TestCase):
    def test_check_acl_adr_grafo_0_intenta_escribir(self):
        with self.assertRaises(ValueError):
            check_acl_adr("GRAFO_0", TipoADR.DECISION_IMPLEMENTACION)

    def test_check_acl_adr_grafo_1_intenta_escribir(self):
        with self.assertRaises(ValueError):
            check_acl_adr("GRAFO_1", TipoADR.DECISION_IMPLEMENTACION)

    def test_check_acl_adr_grafo_2_escribe_formal(self):
        check_acl_adr("GRAFO_2", TipoADR.FORMAL)

    def test_check_acl_adr_grafo_2_escribe_decision(self):
        check_acl_adr("GRAFO_2", TipoADR.DECISION_IMPLEMENTACION)

    def test_check_acl_adr_grafo_3_escribe_formal(self):
        with self.assertRaises(ValueError):
            check_acl_adr("GRAFO_3", TipoADR.FORMAL)

    def test_check_acl_adr_grafo_3_escribe_decision(self):
        check_acl_adr("GRAFO_3", TipoADR.DECISION_IMPLEMENTACION)

    def test_check_acl_adr_grafo_4_escribe_decision(self):
        check_acl_adr("GRAFO_4", TipoADR.DECISION_IMPLEMENTACION)


class TestCheckAclInterrupt(unittest.TestCase):
    def test_check_acl_interrupt_todos_grafos_validos(self):
        for grafo_id in ("GRAFO_0", "GRAFO_1", "GRAFO_2", "GRAFO_3", "GRAFO_4"):
            with self.subTest(grafo_id=grafo_id):
                check_acl_interrupt(grafo_id)

    def test_check_acl_interrupt_grafo_desconocido(self):
        with self.assertRaises(ValueError):
            check_acl_interrupt("GRAFO_DESCONOCIDO")


if __name__ == "__main__":
    unittest.main()
