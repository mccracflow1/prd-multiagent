"""Tool Componente Técnico y NFR — Grafo 2.

Herramientas:
  componente_crear        — registra un ComponenteTecnico con sus tecnologías
  componente_leer         — lista todos los ComponentesTécnicos de una feature
  tecnologia_leer         — lista todas las Tecnologías de un componente
  nfr_crear               — registra un NFR con valor numérico (Sub Arquitecto)
  nfr_leer                — lista todos los NFRs de una feature
  nfr_actualizar_estado   — actualiza el estado de un NFR (Sub Crítico/LT)

Respuestas:
  componente_* → ComponenteTecnicoRead
    { id, feature_id, nombre, responsabilidad, creado_en }
  tecnologia_* → TecnologiaRead
    { id, componente_tecnico_id, nombre, version, justificacion, creado_en }
  nfr_*        → NFRRead
    { id, feature_id, metrica, valor, unidad, tipo, estado, creado_en }
"""
from __future__ import annotations

import uuid

from ...database import get_session
from ...models.domain import EstadoNFR, TipoNFR
from ...services import componente_service, nfr_service, tecnologia_service
from ..instance import mcp
from ..serializer import _ser

# ─── Constantes ───────────────────────────────────────────────────────────────
_MSG_NFR_NO_ENCONTRADO = "NFR {nfr_id} no encontrado."


@mcp.tool()
async def componente_crear(
    feature_id: str,
    nombre: str,
    responsabilidad: str,
    tecnologias: list[dict] | None = None,
) -> dict:
    """
    Grafo 2 — Sub Arquitecto registra un ComponenteTecnico con sus tecnologías.

    tecnologias (opcional):
      [{ nombre: str, version?: str, justificacion?: str }]

    Respuesta: ComponenteTecnicoRead
      { id, feature_id, nombre, responsabilidad, creado_en }
    """
    async with get_session() as db:
        componente = await componente_service.create(
            db,
            obj_in={
                "feature_id": uuid.UUID(feature_id),
                "nombre": nombre,
                "responsabilidad": responsabilidad,
            },
        )
        if tecnologias:
            for tec in tecnologias:
                await tecnologia_service.create(
                    db,
                    obj_in={"componente_tecnico_id": componente.id, **tec},
                )
        componente = await componente_service.get(db, componente.id)
        return _ser(componente)


@mcp.tool()
async def componente_leer(
    feature_id: str,
) -> list[dict]:
    """
    Lee todos los ComponentesTécnicos registrados para una feature.

    Usado por Grafos 3 y 4 para verificar consistencia arquitectónica y
    asignar HUs a los componentes correctos.

    Respuesta: lista de ComponenteTecnicoRead
      [{ id, feature_id, nombre, responsabilidad, creado_en }]
    """
    async with get_session() as db:
        componentes = await componente_service.listar_por_feature(
            db, feature_id=uuid.UUID(feature_id)
        )
        return _ser(componentes)


@mcp.tool()
async def tecnologia_leer(
    componente_id: str,
) -> list[dict]:
    """
    Lee todas las Tecnologías asociadas a un ComponenteTecnico.

    Usado por Grafos 3 y 4 para leer el stack tecnológico por componente
    y verificar consistencia con las HUs y el PRD.

    Respuesta: lista de TecnologiaRead
      [{ id, componente_tecnico_id, nombre, version, justificacion, creado_en }]
    """
    async with get_session() as db:
        tecnologias = await tecnologia_service.listar_por_componente(
            db, componente_tecnico_id=uuid.UUID(componente_id)
        )
        return _ser(tecnologias)


@mcp.tool()
async def nfr_crear(
    feature_id: str,
    metrica: str,
    valor: float,
    unidad: str,
    tipo: str,
) -> dict:
    """
    Grafo 2 — Sub Arquitecto registra un NFR con valor numérico explícito.

    tipo: LATENCIA | DISPONIBILIDAD | THROUGHPUT | SEGURIDAD

    Ejemplos:
      metrica='p95_latency',   valor=200.0, unidad='ms',      tipo='LATENCIA'
      metrica='uptime',        valor=99.9,  unidad='%',        tipo='DISPONIBILIDAD'
      metrica='requests_per_s',valor=1000,  unidad='rps',      tipo='THROUGHPUT'
      metrica='auth_timeout',  valor=30.0,  unidad='minutos',  tipo='SEGURIDAD'

    El NFR se crea con estado=BORRADOR; se confirma en DSR checklist (nfr_actualizar_estado).

    Respuesta: NFRRead
      { id, feature_id, metrica, valor, unidad, tipo, estado, creado_en }
    """
    async with get_session() as db:
        nfr = await nfr_service.create(
            db,
            obj_in={
                "feature_id": uuid.UUID(feature_id),
                "metrica": metrica,
                "valor": valor,
                "unidad": unidad,
                "tipo": TipoNFR(tipo),
                "estado": EstadoNFR.BORRADOR,
            },
        )
        return _ser(nfr)


@mcp.tool()
async def nfr_leer(
    feature_id: str,
) -> list[dict]:
    """
    Lee todos los NFRs registrados para una feature.

    Usado por Sub Crítico (Grafo 2) para verificar el item 1 del DSR checklist:
    "GI Final completo con NFRs con valores numéricos (p95, uptime %, TPS, security)".

    Respuesta: lista de NFRRead
      [{ id, feature_id, metrica, valor, unidad, tipo, estado, creado_en }]
    """
    async with get_session() as db:
        nfrs = await nfr_service.listar_por_feature(
            db, feature_id=uuid.UUID(feature_id)
        )
        return _ser(nfrs)


@mcp.tool()
async def nfr_actualizar_estado(
    nfr_id: str,
    estado: str,
) -> dict:
    """
    Actualiza el estado de un NFR.

    Flujo de estados: BORRADOR → EN_REVISION → CONFIRMADO

    Usado por GRAFO_2 tras aprobación del LT en el DSR checklist para
    confirmar que los NFRs tienen valores numéricos válidos.

    estado: BORRADOR | EN_REVISION | CONFIRMADO

    Respuesta: NFRRead
      { id, feature_id, metrica, valor, unidad, tipo, estado, creado_en }
    """
    async with get_session() as db:
        nfr = await nfr_service.update(
            db,
            id=uuid.UUID(nfr_id),
            obj_in={"estado": EstadoNFR(estado)},
        )
        if not nfr:
            raise ValueError(_MSG_NFR_NO_ENCONTRADO.format(nfr_id=nfr_id))
        return _ser(nfr)
