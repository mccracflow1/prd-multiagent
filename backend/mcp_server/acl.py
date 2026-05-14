"""Control de acceso por grafo — qué puede escribir cada uno.

ACL Matrix (fuente: AGENTS.md § ACL Matrix by Graph):
  GRAFO_0 → escribe SE_DIAG, SE_COMP, CONTEXTO_SESION          — READ ADR only
  GRAFO_1 → escribe GI_BORRADOR, SESION_ELICITACION, CONTEXTO_SESION — READ ADR only
  GRAFO_2 → escribe GI_FINAL, CONTEXTO_SESION, ADR (FORMAL + DECISION), NFR, ComponenteTecnico
  GRAFO_3 → escribe PLAN_DESARROLLO, HISTORIA_USUARIO, CONTEXTO_SESION, ADR (DECISION only)
  GRAFO_4 → escribe PRD, CONTEXTO_SESION, ADR (DECISION only)
  TODOS   → pueden crear InterruptHITL
"""
from __future__ import annotations

from ..models.domain import TipoADR, TipoArtefacto

# ─── Identificadores canónicos de cada grafo ──────────────────────────────────
GRAFO_0 = "GRAFO_0"
GRAFO_1 = "GRAFO_1"
GRAFO_2 = "GRAFO_2"
GRAFO_3 = "GRAFO_3"
GRAFO_4 = "GRAFO_4"

# ─── Artefactos que cada grafo puede ESCRIBIR ─────────────────────────────────
_ACL_ARTEFACTO: dict[str, set[TipoArtefacto]] = {
    GRAFO_0: {
        TipoArtefacto.SE_DIAG,
        TipoArtefacto.SE_COMP,
        TipoArtefacto.CONTEXTO_SESION,
    },
    GRAFO_1: {
        TipoArtefacto.GI_BORRADOR,
        TipoArtefacto.SESION_ELICITACION,
        TipoArtefacto.CONTEXTO_SESION,
    },
    GRAFO_2: {
        TipoArtefacto.GI_FINAL,
        TipoArtefacto.CONTEXTO_SESION,
    },
    GRAFO_3: {
        TipoArtefacto.PLAN_DESARROLLO,
        TipoArtefacto.HISTORIA_USUARIO,
        TipoArtefacto.CONTEXTO_SESION,
    },
    GRAFO_4: {
        TipoArtefacto.PRD,
        TipoArtefacto.CONTEXTO_SESION,
    },
}

# ─── Permisos de escritura de ADR ─────────────────────────────────────────────
# GRAFO_0 y GRAFO_1: solo lectura
_GRAFOS_PUEDEN_ESCRIBIR_ADR: set[str] = {GRAFO_2, GRAFO_3, GRAFO_4}
# Solo GRAFO_2 puede escribir ADR de tipo FORMAL
_GRAFOS_ADR_FORMAL: set[str] = {GRAFO_2}

# ─── Grafos válidos para InterruptHITL ────────────────────────────────────────
_TODOS_GRAFOS: set[str] = {GRAFO_0, GRAFO_1, GRAFO_2, GRAFO_3, GRAFO_4}

# ─── Mensajes de error ────────────────────────────────────────────────────────
_MSG_NO_PUEDE_ESCRIBIR = "ACL: {grafo_id} no puede escribir {tipo}. Permitidos: {permitidos}"
_MSG_ADR_SOLO_LECTURA = "ACL: {grafo_id} no puede escribir ADRs (solo lectura en Grafos 0 y 1)."
_MSG_ADR_FORMAL_SOLO_G2 = (
    "ACL: solo GRAFO_2 puede escribir ADR de tipo FORMAL. "
    "GRAFO_3 y GRAFO_4 solo pueden escribir DECISION_IMPLEMENTACION."
)
_MSG_GRAFO_DESCONOCIDO = "ACL: grafo desconocido '{grafo_id}'. Valores válidos: {validos}"


def check_acl_artefacto(grafo_id: str, tipo: TipoArtefacto) -> None:
    """Lanza ValueError si el grafo no tiene permiso para escribir el artefacto."""
    permitidos = _ACL_ARTEFACTO.get(grafo_id, set())
    if tipo not in permitidos:
        raise ValueError(
            _MSG_NO_PUEDE_ESCRIBIR.format(
                grafo_id=grafo_id,
                tipo=tipo.value,
                permitidos=[t.value for t in permitidos],
            )
        )


def check_acl_adr(grafo_id: str, tipo_adr: TipoADR) -> None:
    """Lanza ValueError si el grafo no tiene permiso para escribir ADRs."""
    if grafo_id not in _GRAFOS_PUEDEN_ESCRIBIR_ADR:
        raise ValueError(_MSG_ADR_SOLO_LECTURA.format(grafo_id=grafo_id))
    if tipo_adr == TipoADR.FORMAL and grafo_id not in _GRAFOS_ADR_FORMAL:
        raise ValueError(_MSG_ADR_FORMAL_SOLO_G2)


def check_acl_interrupt(grafo_id: str) -> None:
    """Lanza ValueError si el grafo_id no es un grafo conocido."""
    if grafo_id not in _TODOS_GRAFOS:
        raise ValueError(
            _MSG_GRAFO_DESCONOCIDO.format(
                grafo_id=grafo_id,
                validos=sorted(_TODOS_GRAFOS),
            )
        )
