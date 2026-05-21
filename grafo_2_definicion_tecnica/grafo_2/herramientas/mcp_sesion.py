"""mcp_sesion.py — Tool Sesión: persiste TandaPreguntas y respuestas del LT en MCP.

Grafo 2 escribe sesiones de definición técnica y tandas de preguntas técnicas en MCP.
Análogo a mcp_sesion.py del Grafo 1, adaptado para el actor LT.

MCP tools reales (nombres verificados contra el servidor):
  - sesion_crear(feature_id) → dict  {id, ...}
  - tanda_crear(sesion_id, numero_ronda, preguntas_por_worker) → dict  {id, ...}
  - respuesta_registrar(tanda_id, actor_id, respuestas) → dict  {id, ...}
  - sesion_leer(feature_id) → dict | None
  - tanda_leer(sesion_id) → list[dict]
  - respuesta_leer(tanda_id) → dict | None
  - contexto_upsert(feature_id, grafo_id, contenido) → dict
"""
from __future__ import annotations

import time
from typing import Any

import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from grafo_2.herramientas.mcp_cliente import mcp_client
from grafo_2.observabilidad.trazas import get_tracer

logger = structlog.get_logger(__name__)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def crear_sesion_tecnica(feature_id: str) -> str:
    """Crea una nueva sesión de definición técnica en MCP.

    MCP tool: sesion_crear(feature_id) → dict {id, ...}

    Returns:
        sesion_id (str UUID) de la sesión creada.
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="sesion_crear")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.sesion_crear") as span:
        span.set_attribute("mcp.tool", "sesion_crear")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="sesion_crear",
                arguments={"feature_id": feature_id, "grafo_id": "GRAFO_2"},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            sesion_id: str = result["id"]
            log.info("mcp_sesion.creada", sesion_id=sesion_id)
            return sesion_id
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_sesion.crear.error", error=str(exc))
            raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def escribir_tanda_tecnica(
    feature_id: str,
    sesion_id: str,
    ronda: int,
    preguntas: list[dict[str, Any]],
) -> str:
    """Persiste una tanda de preguntas técnicas del Sub Crítico en MCP.

    MCP tool: tanda_crear(sesion_id, numero_ronda, preguntas_por_worker) → dict {id, ...}
    preguntas_por_worker: { "<worker_name>": [{ id, texto, categoria, prioridad }] }

    Returns:
        tanda_id (str UUID) de la tanda persistida.
    """
    log = logger.bind(feature_id=feature_id, sesion_id=sesion_id, ronda=ronda)

    # Agrupar preguntas por worker para el formato que espera tanda_crear
    preguntas_por_worker: dict[str, list[dict[str, Any]]] = {}
    for p in preguntas:
        worker = p.get("worker", "SUB_CRITICO")
        preguntas_por_worker.setdefault(worker, []).append(p)

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.tanda_crear") as span:
        span.set_attribute("mcp.tool", "tanda_crear")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="tanda_crear",
                arguments={
                    "sesion_id": sesion_id,
                    "numero_ronda": ronda,
                    "preguntas_por_worker": preguntas_por_worker,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            tanda_id: str = result["id"]
            log.info("mcp_sesion.tanda_tecnica_escrita", tanda_id=tanda_id, n_preguntas=len(preguntas))
            return tanda_id
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_sesion.tanda_tecnica.error", error=str(exc))
            raise


async def leer_sesion_tecnica(feature_id: str) -> dict[str, Any] | None:
    """Lee la sesión activa de definición técnica desde MCP.

    MCP tool: sesion_leer(feature_id, grafo_id) → dict | None
    Filtra por GRAFO_2 para no colisionar con sesiones de Grafo 1.
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="sesion_leer")
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.sesion_leer") as span:
        span.set_attribute("mcp.tool", "sesion_leer")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="sesion_leer",
                arguments={"feature_id": feature_id, "grafo_id": "GRAFO_2"},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_sesion.leer.error", error=str(exc))
            return None


async def leer_tandas_tecnicas(sesion_id: str) -> list[dict[str, Any]]:
    """Lee todas las tandas técnicas de una sesión desde MCP.

    MCP tool: tanda_leer(sesion_id) → list[dict]
    """
    log = logger.bind(sesion_id=sesion_id, mcp_tool="tanda_leer")
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.tanda_leer") as span:
        span.set_attribute("mcp.tool", "tanda_leer")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="tanda_leer",
                arguments={"sesion_id": sesion_id},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            if isinstance(result, list):
                return result
            return []
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_sesion.tandas_tecnicas.error", error=str(exc))
            return []


async def leer_respuesta_tanda(tanda_id: str) -> dict[str, Any] | None:
    """Lee la respuesta del LT a una tanda técnica desde MCP.

    MCP tool: respuesta_leer(tanda_id) → dict | None
    """
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.respuesta_leer") as span:
        span.set_attribute("mcp.tool", "respuesta_leer")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="respuesta_leer",
                arguments={"tanda_id": tanda_id},
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            return result  # type: ignore[no-any-return]
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            return None


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def registrar_respuesta_lt(
    tanda_id: str,
    actor_id: str,
    respuesta_texto: str,
    preguntas: list[dict[str, Any]],
) -> str | None:
    """Persiste la respuesta del LT a una tanda técnica en MCP.

    MCP tool: respuesta_registrar(tanda_id, actor_id, respuestas) → dict {id, ...}
    respuestas: { "<pregunta_id>": "<texto_respuesta>" }

    La respuesta del LT es texto libre — la mapeamos contra todas las preguntas
    de la tanda porque el LT responde de forma narrativa (no por pregunta individual).

    Returns:
        respuesta_id (str UUID) o None si falla.
    """
    log = logger.bind(tanda_id=tanda_id, mcp_tool="respuesta_registrar")

    # Mapear la respuesta narrativa del LT contra cada pregunta de la tanda
    respuestas: dict[str, str] = (
        {
            p.get("id", f"q-{i}"): respuesta_texto
            for i, p in enumerate(preguntas)
        }
        if preguntas
        else {"general": respuesta_texto}
    )

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.respuesta_registrar") as span:
        span.set_attribute("mcp.tool", "respuesta_registrar")
        t_start = time.monotonic()
        try:
            result = await mcp_client.call_tool(
                tool_name="respuesta_registrar",
                arguments={
                    "tanda_id": tanda_id,
                    "actor_id": actor_id,
                    "respuestas": respuestas,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            respuesta_id: str = result["id"]
            log.info("mcp_sesion.respuesta_lt_registrada", respuesta_id=respuesta_id)
            return respuesta_id
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_sesion.respuesta_lt_registrar.error", error=str(exc))
            return None


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    reraise=True,
)
async def upsert_plan_activacion_tecnico(feature_id: str, plan: list[dict[str, Any]]) -> None:
    """Persiste el plan de activación de workers técnicos en el contexto de sesión MCP.

    MCP tool: contexto_upsert(feature_id, grafo_id, contenido) → dict
    """
    log = logger.bind(feature_id=feature_id, mcp_tool="contexto_upsert")

    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.contexto_upsert.plan") as span:
        span.set_attribute("mcp.tool", "contexto_upsert")
        t_start = time.monotonic()
        try:
            await mcp_client.call_tool(
                tool_name="contexto_upsert",
                arguments={
                    "feature_id": feature_id,
                    "grafo_id": "GRAFO_2",
                    "contenido": {"plan_activacion": plan},
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.info("mcp_sesion.plan_activacion_persistido", n_workers=len(plan))
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.error("mcp_sesion.plan_activacion.error", error=str(exc))
            raise


async def actualizar_aportes_tanda(
    tanda_id: str,
    aportes_workers: dict[str, Any],
) -> None:
    """Persiste los aportes de workers y Sub Crítico para la tanda en MCP.

    MCP tool: tanda_actualizar_aportes(tanda_id, aportes_workers) → dict

    aportes_workers: {
        "workers": [...],
        "sub_critico": { analisis, itemsAbiertos, itemsCerrados, completitudTotal, ... }
    }
    Falla silenciosamente — no bloquea el flujo de definición técnica.
    """
    log = logger.bind(tanda_id=tanda_id, mcp_tool="tanda_actualizar_aportes")
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.tanda_actualizar_aportes") as span:
        span.set_attribute("mcp.tool", "tanda_actualizar_aportes")
        t_start = time.monotonic()
        try:
            await mcp_client.call_tool(
                tool_name="tanda_actualizar_aportes",
                arguments={
                    "tanda_id": tanda_id,
                    "aportes_workers": aportes_workers,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.info("mcp_sesion.aportes_persistidos", tanda_id=tanda_id)
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.warning("mcp_sesion.aportes.error_silencioso", error=str(exc))


async def registrar_cierre_sesion(
    sesion_id: str,
    resumen_cierre: dict[str, Any],
) -> None:
    """Persiste el resumen de cierre de la sesión en MCP.

    MCP tool: sesion_registrar_cierre(sesion_id, resumen_cierre) → dict
    Falla silenciosamente — no bloquea el cierre del grafo.
    """
    log = logger.bind(sesion_id=sesion_id, mcp_tool="sesion_registrar_cierre")
    tracer = get_tracer()
    with tracer.start_as_current_span("mcp.sesion_registrar_cierre") as span:
        span.set_attribute("mcp.tool", "sesion_registrar_cierre")
        t_start = time.monotonic()
        try:
            await mcp_client.call_tool(
                tool_name="sesion_registrar_cierre",
                arguments={
                    "sesion_id": sesion_id,
                    "resumen_cierre": resumen_cierre,
                },
            )
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.info("mcp_sesion.cierre_registrado", sesion_id=sesion_id)
        except Exception as exc:
            span.set_attribute("mcp.duration_ms", round((time.monotonic() - t_start) * 1000, 2))
            log.warning("mcp_sesion.cierre.error_silencioso", error=str(exc))
