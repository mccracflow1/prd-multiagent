"""MCP Server — canal agente de botsquad-studio.
Puerto: 8001 (streamable-http).

Reglas de canal:
  - Este servidor es el ÚNICO que escribe artefactos de agente en PostgreSQL.
  - La API Backend NUNCA escribe aquí directamente.
  - Los grafos LangGraph NUNCA van a SQL directamente; usan estas herramientas.
  - Toda escritura pasa por ACL (acl.py) + versionado en los servicios.

Herramientas disponibles (11 Tool Groups):

  Tool Feature        feature_leer

  Tool ADR            adr_consulta_inicial, adr_consulta_por_capa,
                      adr_leer, adr_crear, adr_actualizar_estado

  Tool GI             gi_leer, gi_escribir

  Tool Contexto       contexto_upsert, contexto_leer

  Tool Diagnóstico    diagnostico_escribir, comprension_escribir,
                      diagnostico_leer, comprension_leer

  Tool Sesión         sesion_crear, sesion_leer, sesion_avanzar_ronda,
                      sesion_cerrar, tanda_crear, tanda_leer,
                      respuesta_registrar, respuesta_leer

  Tool Componente/NFR componente_crear, componente_leer, tecnologia_leer,
                      nfr_crear, nfr_leer, nfr_actualizar_estado

  Tool Plan y HU      plan_crear, plan_leer, plan_aprobar,
                      hu_crear_batch, hu_leer, hu_actualizar,
                      hu_marcar_con_prd, criterio_leer

  Tool PRD            prd_leer, prd_leer_uno, prd_crear, prd_actualizar,
                      prd_aprobar, prd_guardar_feedback

  Tool Interrupt HITL interrupt_crear, interrupt_leer_activo
"""
from .instance import mcp  # noqa: F401  (re-exportado para main_mcp.py)

# ── Registra todos los Tool Groups (importar activa los @mcp.tool()) ──────────
from .tools import feature    # noqa: F401
from .tools import adr        # noqa: F401
from .tools import gi         # noqa: F401
from .tools import contexto   # noqa: F401
from .tools import diagnostico  # noqa: F401
from .tools import sesion     # noqa: F401
from .tools import componente  # noqa: F401
from .tools import plan_hu    # noqa: F401
from .tools import prd        # noqa: F401
from .tools import interrupt  # noqa: F401


# ── Health endpoint — docker-compose healthcheck y /ready de grafos ───────────

@mcp.custom_route("/health", methods=["GET"])
async def health_check(request):
    """Liveness probe — retorna HTTP 200 {"status": "ok"}."""
    from starlette.responses import JSONResponse
    return JSONResponse({"status": "ok"})


__all__ = ["mcp"]
