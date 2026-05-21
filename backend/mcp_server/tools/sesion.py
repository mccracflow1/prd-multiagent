"""Tool Sesión Elicitación — Grafo 1: sesión, tandas, respuestas.

Herramientas:
  sesion_crear              — crea la sesión (Orquestador al arrancar Grafo 1)
  sesion_leer               — lee la sesión activa
  sesion_avanzar_ronda      — incrementa numero_rondas
  sesion_cerrar             — cierra la sesión (Sub Crítico aprueba cierre)
  sesion_registrar_cierre   — persiste el resumen de cierre de la sesión
  tanda_crear               — escribe la tanda de preguntas (Sub Crítico)
  tanda_leer                — lista todas las tandas de una sesión
  tanda_actualizar_aportes  — persiste aportes de workers y Sub Crítico de una tanda
  respuesta_registrar       — registra respuesta del PO tras interrupt HITL
  respuesta_leer            — lee la respuesta registrada para una tanda

Respuestas:
  sesion_*       → SesionElicitacionRead
    { id, feature_id, estado, numero_rondas, iniciada_en, cerrada_en }
  tanda_*        → TandaPreguntasRead
    { id, sesion_id, numero_ronda, preguntas_por_worker, estado, creada_en }
  respuesta_*    → RespuestaHumanoRead
    { id, tanda_id, actor_id, respuestas, respondida_en }
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from ...database import get_session
from ...models.domain import EstadoSesion
from ...services import respuesta_service, sesion_service, tanda_service
from ..instance import mcp
from ..serializer import _ser

# ─── Constantes ───────────────────────────────────────────────────────────────
_NUMERO_RONDAS_INICIAL = 0
_MSG_SESION_NO_ENCONTRADA = "Sesión {sesion_id} no encontrada."
_MSG_SESION_YA_CERRADA = "Sesión {sesion_id} ya está cerrada (cerrada_en={cerrada_en})."
_MSG_TANDA_NO_ENCONTRADA = "Tanda {tanda_id} no encontrada."
_LIMIT_RESPUESTA_LEER = 1


@mcp.tool()
async def sesion_crear(
    feature_id: str,
    grafo_id: str = "GRAFO_1",
) -> dict:
    """
    Grafo 1 — Orquestador crea la sesión de elicitación al inicio del grafo.

    Crea la sesión con estado=ACTIVA y numero_rondas=0.
    Solo debe existir una sesión activa por feature y grafo en simultáneo.

    Args:
        feature_id: UUID de la feature.
        grafo_id: Identificador del grafo que crea la sesión ('GRAFO_1' | 'GRAFO_2').

    Respuesta: SesionElicitacionRead
      { id, feature_id, estado, numero_rondas, iniciada_en, cerrada_en, grafo_id }
    """
    async with get_session() as db:
        sesion = await sesion_service.create(
            db,
            obj_in={
                "feature_id": uuid.UUID(feature_id),
                "numero_rondas": _NUMERO_RONDAS_INICIAL,
                "grafo_id": grafo_id,
            },
        )
        return _ser(sesion)


@mcp.tool()
async def sesion_leer(
    feature_id: str,
    grafo_id: str | None = None,
) -> dict | None:
    """
    Lee la sesión activa de una feature, opcionalmente filtrada por grafo.

    Retorna la sesión con estado=ACTIVA más reciente para el feature_id dado.
    Útil para recuperar el contexto al reanudar tras un interrupt HITL.

    Args:
        feature_id: UUID de la feature.
        grafo_id: Filtro opcional por grafo ('GRAFO_1' | 'GRAFO_2').
                  Si es None, retorna la sesión activa más reciente sin importar el grafo.

    Respuesta: SesionElicitacionRead
      { id, feature_id, estado, numero_rondas, iniciada_en, cerrada_en, grafo_id }
      null si no existe sesión activa.
    """
    async with get_session() as db:
        sesion = await sesion_service.get_activa(
            db, feature_id=uuid.UUID(feature_id), grafo_id=grafo_id
        )
        return _ser(sesion)


@mcp.tool()
async def sesion_avanzar_ronda(
    sesion_id: str,
) -> dict:
    """
    Grafo 1 — Orquestador incrementa el contador de rondas al iniciar cada nueva ronda.

    Llamar al inicio de cada iteración del loop de elicitación antes de
    lanzar los 7 workers en paralelo (Send API).

    Respuesta: SesionElicitacionRead
      { id, feature_id, estado, numero_rondas, iniciada_en, cerrada_en }
    """
    async with get_session() as db:
        sesion = await sesion_service.get(db, uuid.UUID(sesion_id))
        if not sesion:
            raise ValueError(_MSG_SESION_NO_ENCONTRADA.format(sesion_id=sesion_id))
        sesion = await sesion_service.update(
            db,
            id=uuid.UUID(sesion_id),
            obj_in={"numero_rondas": sesion.numero_rondas + 1},
        )
        return _ser(sesion)


@mcp.tool()
async def sesion_cerrar(
    sesion_id: str,
) -> dict:
    """
    Grafo 1 — Sub Crítico cierra la sesión cuando no hay ítems abiertos.

    Marca la sesión como CERRADA y registra cerrada_en con timestamp UTC actual.
    Precondición: Sub Crítico validó que todos los ítems están resueltos.
    Tras este paso el Orquestador señaliza ELICITACION_COMPLETADA al API Backend.

    Respuesta: SesionElicitacionRead
      { id, feature_id, estado, numero_rondas, iniciada_en, cerrada_en }
    """
    async with get_session() as db:
        sesion = await sesion_service.get(db, uuid.UUID(sesion_id))
        if not sesion:
            raise ValueError(_MSG_SESION_NO_ENCONTRADA.format(sesion_id=sesion_id))
        if sesion.estado == EstadoSesion.CERRADA:
            raise ValueError(
                _MSG_SESION_YA_CERRADA.format(
                    sesion_id=sesion_id, cerrada_en=sesion.cerrada_en
                )
            )
        sesion = await sesion_service.update(
            db,
            id=uuid.UUID(sesion_id),
            obj_in={
                "estado": EstadoSesion.CERRADA,
                "cerrada_en": datetime.now(timezone.utc),
            },
        )
        return _ser(sesion)


@mcp.tool()
async def tanda_crear(
    sesion_id: str,
    numero_ronda: int,
    preguntas_por_worker: dict,
) -> dict:
    """
    Grafo 1 — Sub Crítico escribe la tanda de preguntas tras cada ronda.

    preguntas_por_worker:
      {
        "<worker_name>": [
          { id: str, texto: str, categoria: str, prioridad: "ALTA"|"MEDIA"|"BAJA" }
        ]
      }

    La tanda se crea con estado=PENDIENTE. Pasa a RESPONDIDA tras respuesta_registrar.

    Respuesta: TandaPreguntasRead
      { id, sesion_id, numero_ronda, preguntas_por_worker, estado, creada_en }
    """
    async with get_session() as db:
        tanda = await tanda_service.create(
            db,
            obj_in={
                "sesion_id": uuid.UUID(sesion_id),
                "numero_ronda": numero_ronda,
                "preguntas_por_worker": preguntas_por_worker,
            },
        )
        return _ser(tanda)


@mcp.tool()
async def respuesta_registrar(
    tanda_id: str,
    actor_id: str,
    respuestas: dict,
) -> dict:
    """
    Grafo 1 — Orquestador registra la respuesta del PO tras el interrupt HITL.

    respuestas: { "<pregunta_id>": "<texto_respuesta>", ... }

    Marca la tanda como RESPONDIDA automáticamente.
    actor_id: UUID del usuario PO que respondió.

    Respuesta: RespuestaHumanoRead
      { id, tanda_id, actor_id, respuestas, respondida_en }
    """
    async with get_session() as db:
        respuesta = await respuesta_service.create(
            db,
            obj_in={
                "tanda_id": uuid.UUID(tanda_id),
                "actor_id": uuid.UUID(actor_id),
                "respuestas": respuestas,
            },
        )
        await tanda_service.marcar_respondida(db, id=uuid.UUID(tanda_id))
        return _ser(respuesta)


@mcp.tool()
async def tanda_leer(
    sesion_id: str,
) -> list[dict]:
    """
    Lee todas las tandas de preguntas de una sesión, ordenadas por ronda.

    Usado por el Orquestador de Grafo 1 para mostrar el historial completo
    de preguntas al reanudar tras un interrupt HITL o al revisar el progreso
    de la elicitación.

    Respuesta: lista de TandaPreguntasRead
      [{ id, sesion_id, numero_ronda, preguntas_por_worker, estado, creada_en }]
    """
    async with get_session() as db:
        tandas = await tanda_service.listar_por_sesion(
            db, sesion_id=uuid.UUID(sesion_id)
        )
        return _ser(tandas)


@mcp.tool()
async def respuesta_leer(
    tanda_id: str,
) -> dict | None:
    """
    Lee la respuesta del PO para una tanda específica.

    Usado por el Orquestador de Grafo 1 al reanudar tras HITL para recuperar
    las respuestas del PO y redistribuirlas a los workers correspondientes.

    Respuesta: RespuestaHumanoRead
      { id, tanda_id, actor_id, respuestas, respondida_en }
      null si la tanda todavía no tiene respuesta.
    """
    async with get_session() as db:
        resultados = await respuesta_service.list(
            db, tanda_id=uuid.UUID(tanda_id), limit=_LIMIT_RESPUESTA_LEER
        )
        return _ser(resultados[0]) if resultados else None


@mcp.tool()
async def tanda_actualizar_aportes(
    tanda_id: str,
    aportes_workers: dict,
) -> dict:
    """
    Grafo 1 — Persiste los aportes de workers y Sub Crítico para una tanda.

    Debe llamarse tras acumular los aportes de la ronda, antes del interrupt HITL.
    Permite rehidratar el historial del chat (worker cards + critico card) al recargar.

    aportes_workers:
      {
        "workers": [
          {
            "subagente": str,
            "ronda": int,
            "analisis": str,
            "preguntasGeneradas": [...],
            "respuestasInternas": [...]
          }
        ],
        "sub_critico": {
          "analisis": str,
          "itemsAbiertos": [...],
          "itemsCerrados": [...],
          "completitudTotal": bool,
          "preguntasParaWorkers": {...}
        }
      }

    Respuesta: TandaPreguntasRead (con aportes_workers actualizado)
      { id, sesion_id, numero_ronda, preguntas_por_worker, aportes_workers, estado, creada_en }
    """
    async with get_session() as db:
        tanda = await tanda_service.actualizar_aportes(
            db,
            id=uuid.UUID(tanda_id),
            aportes_workers=aportes_workers,
        )
        if tanda is None:
            raise ValueError(_MSG_TANDA_NO_ENCONTRADA.format(tanda_id=tanda_id))
        return _ser(tanda)


@mcp.tool()
async def sesion_registrar_cierre(
    sesion_id: str,
    resumen_cierre: dict,
) -> dict:
    """
    Grafo 1 — Persiste el resumen de cierre de la sesión de elicitación.

    Debe llamarse en señalizar_completado cuando la elicitación termina exitosamente.
    Permite rehidratar el critico card de cierre al recargar el historial.

    resumen_cierre:
      {
        "rondas_completadas": int,
        "items_cerrados": [...],
        "workers_activos": [...],
        "analisis_final": str
      }

    Respuesta: SesionElicitacionRead (con resumen_cierre actualizado)
      { id, feature_id, estado, numero_rondas, iniciada_en, cerrada_en, resumen_cierre }
    """
    async with get_session() as db:
        sesion = await sesion_service.registrar_cierre(
            db,
            id=uuid.UUID(sesion_id),
            resumen_cierre=resumen_cierre,
        )
        if sesion is None:
            raise ValueError(_MSG_SESION_NO_ENCONTRADA.format(sesion_id=sesion_id))
        return _ser(sesion)
