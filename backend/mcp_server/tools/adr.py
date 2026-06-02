"""Tool ADR — Biblioteca de Decisiones Multi-Alcance.

Herramientas:
  adr_consulta_inicial  — lectura de arranque (todos los grafos)
  adr_consulta_por_capa — lectura filtrada por capa (todos los grafos)
  adr_leer              — lee un ADR específico por su ID
  adr_crear             — escritura (GRAFO_2, GRAFO_3, GRAFO_4)
  adr_actualizar_estado — solo GRAFO_2

Respuesta de todas las herramientas: ADRRead
  { id, feature_id, proyecto_id, titulo, contexto, alternativas,
    decision_elegida, consecuencias, tipo_adr, alcance, capa,
    grafo_origen, subagente, estado, creado_en }
"""
from __future__ import annotations

import uuid

from ...database import get_session
from ...models.domain import AlcanceADR, CapaADR, EstadoADR, TipoADR
from ...services import adr_service
from ..acl import check_acl_adr
from ..instance import mcp
from ..serializer import _ser

# ─── Constantes ───────────────────────────────────────────────────────────────
_GRAFO_ACTUALIZAR_ESTADO = "GRAFO_2"
_ESTADO_ADR_DEFAULT = "BORRADOR"
_MIN_ALTERNATIVAS_FORMAL = 2

_MSG_PROYECTO_VACIO = "proyecto_id no puede ser vacío."
_MSG_ADR_FORMAL_ALT = (
    "ADR FORMAL requiere mínimo 2 alternativas "
    "con formato [{ titulo, pros: [str], contras: [str] }]."
)
_MSG_SOLO_G2_ESTADO = "ACL: solo GRAFO_2 puede actualizar el estado de un ADR."
_MSG_ADR_NO_ENCONTRADO = "ADR {adr_id} no encontrado."


@mcp.tool()
async def adr_consulta_inicial(
    proyecto_id: str,
    feature_id: str | None = None,
) -> list[dict]:
    """
    Consulta de ADRs al arrancar cualquier grafo.

    Retorna ADRs con alcance GLOBAL ∪ PROYECTO ∪ FEATURE, estado APROBADO o VIGENTE.
    Ordenado: GLOBAL primero, luego PROYECTO, luego FEATURE, DESC por creado_en.
    Todos los grafos (0-4) tienen permiso de lectura.

    Respuesta: lista de ADRRead
      [{ id, feature_id, proyecto_id, titulo, contexto, alternativas,
         decision_elegida, consecuencias, tipo_adr, alcance, capa,
         grafo_origen, subagente, estado, creado_en }]
    """
    if not proyecto_id or not proyecto_id.strip():
        return []
    async with get_session() as db:
        adrs = await adr_service.consulta_inicial_grafo(
            db,
            proyecto_id=uuid.UUID(proyecto_id),
            feature_id=uuid.UUID(feature_id) if feature_id else None,
        )
        return _ser(adrs)


@mcp.tool()
async def adr_consulta_por_capa(
    proyecto_id: str,
    capas: list[str],
    feature_id: str | None = None,
) -> list[dict]:
    """
    Consulta de ADRs filtrada por capas para un worker específico.

    capas: lista de valores CapaADR válidos:
      FRONTEND | BACKEND | BFF | MCP | INFRA | BASE_DE_DATOS | INTEGRACIONES | TRANSVERSAL

    Retorna solo ADRs en las capas indicadas, estado APROBADO o VIGENTE.

    Respuesta: lista de ADRRead
      [{ id, titulo, tipo_adr, alcance, capa, estado, creado_en, ... }]
    """
    if not proyecto_id or not proyecto_id.strip():
        return []
    capa_list = [CapaADR(c) for c in capas]
    async with get_session() as db:
        adrs = await adr_service.consulta_por_capa(
            db,
            proyecto_id=uuid.UUID(proyecto_id),
            feature_id=uuid.UUID(feature_id) if feature_id else None,
            capas=capa_list,
        )
        return _ser(adrs)


@mcp.tool()
async def adr_crear(
    grafo_id: str,
    titulo: str,
    contexto: str,
    decision_elegida: str,
    consecuencias: str,
    tipo_adr: str,
    alcance: str,
    capa: str,
    subagente: str,
    proyecto_id: str,
    feature_id: str | None = None,
    alternativas: list[dict] | None = None,
    estado: str = _ESTADO_ADR_DEFAULT,
) -> dict:
    """
    Crea un ADR (FORMAL o DECISION_IMPLEMENTACION).

    ACL:
      - FORMAL: solo GRAFO_2. Requiere alternativas con mínimo 2 entradas.
        alternativas: [{ titulo: str, pros: [str], contras: [str] }]
        estado=BORRADOR hasta que LT aprueba en HITL (adr_actualizar_estado).
      - DECISION_IMPLEMENTACION: GRAFO_2, GRAFO_3 o GRAFO_4.
        estado=APROBADO por defecto.
      - GRAFO_0 y GRAFO_1 no pueden escribir ADRs (solo lectura).

    Respuesta: ADRRead
      { id, feature_id, proyecto_id, titulo, contexto, alternativas,
        decision_elegida, consecuencias, tipo_adr, alcance, capa,
        grafo_origen, subagente, estado, creado_en }
    """
    tipo = TipoADR(tipo_adr)
    check_acl_adr(grafo_id, tipo)

    if tipo == TipoADR.FORMAL and (
        not alternativas or len(alternativas) < _MIN_ALTERNATIVAS_FORMAL
    ):
        raise ValueError(_MSG_ADR_FORMAL_ALT)

    obj_in = {
        "titulo": titulo,
        "contexto": contexto,
        "decision_elegida": decision_elegida,
        "consecuencias": consecuencias,
        "tipo_adr": tipo,
        "alcance": AlcanceADR(alcance),
        "capa": CapaADR(capa),
        "grafo_origen": grafo_id,
        "subagente": subagente,
        "estado": EstadoADR(estado),
        "proyecto_id": uuid.UUID(proyecto_id) if proyecto_id else None,
        "feature_id": uuid.UUID(feature_id) if feature_id else None,
        "alternativas": alternativas,
    }

    async with get_session() as db:
        adr = await adr_service.upsert(db, obj_in=obj_in)
        return _ser(adr)


@mcp.tool()
async def adr_actualizar_estado(
    grafo_id: str,
    adr_id: str,
    nuevo_estado: str,
) -> dict:
    """
    Actualiza el estado de un ADR (ej. BORRADOR → APROBADO tras HITL del LT).

    ACL: solo GRAFO_2 puede hacer esta operación.
    nuevo_estado: APROBADO | VIGENTE | OBSOLETO

    Respuesta: ADRRead
      { id, titulo, alcance, capa, estado, creado_en, ... }
    """
    if grafo_id != _GRAFO_ACTUALIZAR_ESTADO:
        raise ValueError(_MSG_SOLO_G2_ESTADO)

    async with get_session() as db:
        adr = await adr_service.update(
            db,
            id=uuid.UUID(adr_id),
            obj_in={"estado": EstadoADR(nuevo_estado)},
        )
        if not adr:
            raise ValueError(_MSG_ADR_NO_ENCONTRADO.format(adr_id=adr_id))
        return _ser(adr)


@mcp.tool()
async def adr_leer(
    adr_id: str,
) -> dict | None:
    """
    Lee un ADR específico por su ID.

    Usado por sub-agentes para obtener el detalle completo de un ADR
    referenciado en el GI o en otro artefacto (ej. verificar alternativas,
    tradeoffs, consecuencias antes de tomar una decisión de implementación).

    Respuesta: ADRRead
      { id, feature_id, proyecto_id, titulo, contexto, alternativas,
        decision_elegida, consecuencias, tipo_adr, alcance, capa,
        grafo_origen, subagente, estado, creado_en }
      null si no existe.
    """
    async with get_session() as db:
        adr = await adr_service.get(db, uuid.UUID(adr_id))
        return _ser(adr)
