"""leer_contexto_inicial.py — Nodo 1 del Grafo 2.

Lee desde el MCP Server:
  - GI_BORRADOR   via gi_leer(feature_id, tipo="GI_BORRADOR")       → obligatorio
  - SE_DIAG       via diagnostico_leer(feature_id)                   → opcional (enriquecedor)
  - SE_COMP       via comprension_leer(feature_id)                   → opcional (enriquecedor)

Si la feature tiene repo_url configurada (BROWNFIELD con repositorio):
  - Clona el repo con git clone --depth=1
  - Extrae árbol de carpetas (3 niveles), archivos de manifiesto y README
  - Guarda el resultado en repo_context del estado

El GI Borrador es el artefacto central: contiene 14 secciones de la elicitación funcional
completa (reglas de negocio, casos de uso, criterios de aceptación, viabilidad técnica, etc.)

IMPORTANTE — wrapper MCP vs contenido funcional:
  gi_leer() devuelve { id, feature_id, grafo_id, tipo_artefacto, contenido, version, creado_en }
  El payload funcional del GI está en el campo "contenido".
  Este nodo extrae "contenido" y lo guarda como gi_borrador en el estado.

Si el GI Borrador no existe, el grafo no puede continuar (Grafo 1 no completó).
"""
from __future__ import annotations

import asyncio
from typing import Any

import structlog

from grafo_2.estado import Grafo2Estado
from grafo_2.herramientas.mcp_diagnostico import leer_se_comp, leer_se_diag
from grafo_2.herramientas.mcp_gi import leer_gi_borrador
from grafo_2.herramientas.mcp_sesion import crear_sesion_tecnica
from grafo_2.herramientas.repo_analyzer import analizar_repositorio
from grafo_2.transporte.evento_ws import TipoEventoWS, build_evento
from grafo_2.transporte.ws_manager import ws_manager

logger = structlog.get_logger(__name__)


async def leer_contexto_inicial(estado: Grafo2Estado) -> dict[str, Any]:
    """Nodo: carga el GI Borrador + SE_DIAG + SE_COMP desde el MCP Server.

    Si hay repo_url en el estado, también clona el repositorio y extrae
    su estructura como repo_context para los workers.
    """
    feature_id = estado["feature_id"]
    repo_url = estado.get("repo_url")
    log = logger.bind(feature_id=feature_id, nodo="leer_contexto_inicial")
    log.info("leer_contexto_inicial.INICIO", repo_url=repo_url)

    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.GRAFO_INICIADO,
            feature_id=feature_id,
            payload={"grafo": "GRAFO_2", "mensaje": "Iniciando definición técnica..."},
        ),
    )
    await ws_manager.broadcast(
        feature_id,
        build_evento(
            tipo=TipoEventoWS.ANALIZANDO,
            feature_id=feature_id,
            payload={"nodo": "leer_contexto_inicial", "mensaje": "Cargando contexto inicial..."},
        ),
    )

    # ── 1. GI Borrador (obligatorio) ────────────────────────────────────────
    # gi_leer devuelve el wrapper MCP: { id, feature_id, grafo_id,
    # tipo_artefacto, contenido, version, creado_en }
    # El payload funcional del GI está en el campo "contenido".
    gi_wrapper = await leer_gi_borrador(feature_id)

    if not gi_wrapper:
        log.error("leer_contexto_inicial.GI_BORRADOR_NO_ENCONTRADO")
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.GRAFO_ERROR,
                feature_id=feature_id,
                payload={
                    "nodo": "leer_contexto_inicial",
                    "error": (
                        "GI Borrador no encontrado en MCP. "
                        "El Grafo 2 requiere que el Grafo 1 haya completado exitosamente."
                    ),
                    "reintentos": 0,
                },
            ),
        )
        return {"fase_actual": "ERROR", "error_mensaje": "GI Borrador no encontrado en MCP"}

    # Extraer el contenido funcional del wrapper
    if isinstance(gi_wrapper, dict) and "contenido" in gi_wrapper:
        gi_borrador: dict[str, Any] = gi_wrapper["contenido"]
        gi_borrador_artefacto_id: str = gi_wrapper.get("id", "")
    else:
        # Defensa: si el servidor devuelve directamente el contenido sin wrapper
        gi_borrador = gi_wrapper  # type: ignore[assignment]
        gi_borrador_artefacto_id = ""

    log.info(
        "leer_contexto_inicial.GI_BORRADOR_OK",
        artefacto_id=gi_borrador_artefacto_id,
        secciones=list(gi_borrador.keys()) if isinstance(gi_borrador, dict) else "no-dict",
    )

    # ── 2. SE_DIAG y SE_COMP en paralelo (opcionales, enriquecedores) ───────
    # Estas tools usan diagnostico_leer / comprension_leer — NO gi_leer.
    # Retornan directamente el campo "contenido" (ya extraído en mcp_diagnostico.py).
    se_diag, se_comp = await asyncio.gather(
        leer_se_diag(feature_id),
        leer_se_comp(feature_id),
        return_exceptions=False,
    )

    # ── 3. Clonar repositorio si hay repo_url (BROWNFIELD) ──────────────────
    # Falla silenciosamente: no bloquea el Grafo 2 si el clone falla.
    repo_context: dict[str, Any] | None = None
    if repo_url:
        await ws_manager.broadcast(
            feature_id,
            build_evento(
                tipo=TipoEventoWS.ANALIZANDO,
                feature_id=feature_id,
                payload={
                    "nodo": "leer_contexto_inicial",
                    "mensaje": f"Clonando repositorio para análisis BROWNFIELD: {repo_url}",
                },
            ),
        )
        try:
            repo_context = await analizar_repositorio(repo_url)
            if repo_context:
                log.info(
                    "leer_contexto_inicial.REPO_CLONADO",
                    tree_lines=len(repo_context.get("tree", [])),
                    manifests=list(repo_context.get("manifests", {}).keys()),
                )
            else:
                log.warning(
                    "leer_contexto_inicial.REPO_CLONE_FALLO",
                    repo_url=repo_url,
                    detalle="Continuando sin contexto de repo",
                )
        except Exception as exc:
            log.warning(
                "leer_contexto_inicial.REPO_CLONE_ERROR",
                error=str(exc),
                detalle="Continuando sin contexto de repo",
            )

    # ── 4. Crear sesión de definición técnica en MCP ─────────────────────────
    # Permite persistir tandas de preguntas + respuestas del LT como registros durables.
    sesion_id: str | None = None
    try:
        sesion_id = await crear_sesion_tecnica(feature_id)
        log.info("leer_contexto_inicial.SESION_TECNICA_CREADA", sesion_id=sesion_id)
    except Exception as exc:
        log.warning(
            "leer_contexto_inicial.SESION_TECNICA_ERROR",
            error=str(exc),
            detalle="Continuando sin sesion_id — persistencia de tandas puede fallar",
        )

    log.info(
        "leer_contexto_inicial.COMPLETADO",
        gi_borrador_ok=True,
        se_diag_ok=bool(se_diag),
        se_comp_ok=bool(se_comp),
        repo_context_ok=bool(repo_context),
        sesion_id=sesion_id,
        gi_secciones=list(gi_borrador.keys()) if isinstance(gi_borrador, dict) else [],
    )

    return {
        "gi_borrador": gi_borrador,
        "se_diag": se_diag,
        "se_comp": se_comp,
        "repo_context": repo_context,
        "sesion_id": sesion_id,
        "fase_actual": "INICIANDO",
    }
