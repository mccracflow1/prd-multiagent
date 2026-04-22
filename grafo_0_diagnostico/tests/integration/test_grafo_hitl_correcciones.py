"""T027 — Integration test: HITL correction loop Fase 0.

Escenario completo:
  1. Grafo inicia → analiza idea → emite DIAGNOSTICO_LISTO → pausa en DIAGNOSTICO_REVISION
  2. PO envía CORRECCION → grafo reanuda → aplicar_corr_diag actualiza SE_DIAG
     → emite DIAGNOSTICO_ACTUALIZADO → pausa nuevamente en DIAGNOSTICO_REVISION
  3. PO envía CONFIRMACION → grafo avanza a Fase 1 → elaborar_comprension
     → emite COMPRENSION_LISTA → pausa en COMPRENSION_REVISION

TDD: Este test DEBE FALLAR antes de implementar:
  - T029: nodos/aplicar_corr_diag.py
  - T032: grafo.py aristas correctas (CORRECCION → aplicar_corr_diag → persistir_se_diag,
           CONFIRMACION → elaborar_comprension)
  - T035: nodos/elaborar_comprension.py (para COMPRENSION_LISTA)
  - T037: nodos/persistir_se_comp.py

T046 (also here): dos POSTs simultáneos al mismo interrupt → primero ACEPTADO, segundo DUPLICADO_IGNORADO.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

FEATURE_ID = "feat-hitl-correcciones-001"
PROYECTO_ID = "proj-test-001"
INTERRUPT_UUID_1 = "11111111-1111-1111-1111-111111111111"
INTERRUPT_UUID_2 = "22222222-2222-2222-2222-222222222222"

MOCK_CONTEXTO_VALIDO = {
    "titulo_idea": "Migrar sistema de facturación a microservicios",
    "descripcion_idea": (
        "Dividir el monolito de facturación actual en tres microservicios: "
        "emisión, cobro y reportes. Cada uno con su propia base de datos."
    ),
    "proyecto_id": PROYECTO_ID,
    "lt_responsable_id": "lt-001",
}


# ---------------------------------------------------------------------------
# Schema helpers — builds real Pydantic objects matching schemas.py
# ---------------------------------------------------------------------------


def _make_se_diag(feature_id: str, version: int = 1):
    """Construye un SeDiag válido según schemas.py."""
    from grafo_0.schemas import EvaluacionAlcance, SeDiag, SupuestoImplicito, VacioDetectado

    return SeDiag(
        feature_id=feature_id,
        vaciosDetectados=[
            VacioDetectado(area="SLA", descripcion="Falta definir SLA de disponibilidad")
        ],
        supuestosImplicitos=[
            SupuestoImplicito(supuesto="Se usará Kubernetes para el despliegue", riesgo="No confirmado")
        ],
        contradiccionesDetectadas=[],
        evaluacionAlcance=EvaluacionAlcance(
            tipo="EPICO",
            justificacion="La migración a 3 microservicios requiere al menos 3 sprints",
        ),
        conflictosADR=[],
        correccionesPO="El PO aclaró que el SLA debe ser 99.9%" if version > 1 else None,
        version=version,
    )


def _make_se_comp(feature_id: str):
    """Construye un SeComp válido según schemas.py."""
    from grafo_0.schemas import SeComp

    return SeComp(
        feature_id=feature_id,
        queSeVaAConstruir=(
            "Tres microservicios independientes de facturación: emisión, cobro y reportes, "
            "cada uno con su propia base de datos PostgreSQL"
        ),
        objetivoNegocio=(
            "Reducir el acoplamiento del monolito de facturación y mejorar la escalabilidad "
            "independiente de cada dominio de negocio"
        ),
        valorEntregado="Despliegues independientes por dominio sin afectar otros servicios",
        alcance="Microservicios emisión, cobro y reportes con bases de datos independientes",
        fueraDeAlcance="Módulo de autenticación y gateway de pagos externos",
        dependenciasConocidas=[],
    )


# ---------------------------------------------------------------------------
# MCP mock
# ---------------------------------------------------------------------------

_interrupt_ids = [INTERRUPT_UUID_1, INTERRUPT_UUID_2, "33333333-3333-3333-3333-333333333333"]
_interrupt_call_count = 0


async def _mock_call_tool(tool_name: str, arguments: dict | None = None) -> dict:
    """Side-effect para mcp_client.call_tool."""
    global _interrupt_call_count
    if tool_name == "contexto_leer_feature":
        return MOCK_CONTEXTO_VALIDO
    if tool_name == "interrupt_hitl_crear":
        idx = _interrupt_call_count % len(_interrupt_ids)
        _interrupt_call_count += 1
        return {"interrupt_id": _interrupt_ids[idx]}
    if tool_name == "interrupt_hitl_leer_activo":
        return None
    if tool_name == "interrupt_hitl_marcar_respondido":
        return {"exitoso": True}
    if tool_name == "sesion_upsert_artefacto":
        return {"exitoso": True}
    return {}


# ---------------------------------------------------------------------------
# Test 1: CORRECCION loop Fase 0 → CONFIRMACION → avance a Fase 1
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_hitl_correccion_confirmacion_avanza_fase1() -> None:
    """DIAGNOSTICO_LISTO → CORRECCION → DIAGNOSTICO_ACTUALIZADO → CONFIRMACION → COMPRENSION_LISTA.

    TDD: Falla hasta que T029 (aplicar_corr_diag), T032 (grafo.py),
    T035 (elaborar_comprension) y T037 (persistir_se_comp) estén implementados.
    """
    global _interrupt_call_count
    _interrupt_call_count = 0

    call_count = 0
    feature_id = "feat-correccion-001"
    se_diag_v1 = _make_se_diag(feature_id, version=1)
    se_diag_v2 = _make_se_diag(feature_id, version=2)
    se_comp = _make_se_comp(feature_id)

    respuestas_llm = [se_diag_v1, se_diag_v2, se_comp]

    async def _ainvoke_secuencial(messages):
        nonlocal call_count
        result = respuestas_llm[call_count % len(respuestas_llm)]
        call_count += 1
        return result

    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value.ainvoke = _ainvoke_secuencial

    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_mock_call_tool,
        ),
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm),
        # Los siguientes patches apuntan a módulos que no existen aún (T029, T035)
        # El patch fallará con ModuleNotFoundError → TDD red phase correcto
        patch("grafo_0.nodos.aplicar_corr_diag.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.nodos.elaborar_comprension.AzureChatOpenAI", return_value=mock_llm),
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.broadcast",
            new_callable=AsyncMock,
        ) as mock_broadcast,
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.close_feature_connections",
            new_callable=AsyncMock,
        ),
    ):
        from grafo_0.grafo import compile_graph

        checkpointer = MemorySaver()
        graph = compile_graph(checkpointer)
        config = {"configurable": {"thread_id": feature_id}}

        # ── Invocación 1: leer_contexto → analizar_idea → persistir_se_diag → HITL ──
        await graph.ainvoke({"feature_id": feature_id}, config)

        broadcast_tipos_1 = [
            c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list
        ]
        assert "DIAGNOSTICO_LISTO" in broadcast_tipos_1, (
            f"Primera ejecución debe emitir DIAGNOSTICO_LISTO. Eventos: {broadcast_tipos_1}"
        )
        mock_broadcast.reset_mock()

        # ── Invocación 2: PO envía CORRECCION ──────────────────────────────────────
        await graph.ainvoke(
            Command(resume={
                "tipo": "CORRECCION",
                "payload": {"correcciones": "El SLA debe ser 99.9%. Los sprints son 4, no 3."},
            }),
            config,
        )

        broadcast_tipos_2 = [
            c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list
        ]
        assert "DIAGNOSTICO_ACTUALIZADO" in broadcast_tipos_2, (
            f"CORRECCION debe emitir DIAGNOSTICO_ACTUALIZADO. Eventos: {broadcast_tipos_2}\n"
            "FALLA ESPERADA hasta implementar T029 (aplicar_corr_diag) y T032 (grafo.py)."
        )
        assert "GRAFO_TERMINADO_SIN_ARTEFACTOS" not in broadcast_tipos_2, (
            "CORRECCION no debe terminar el grafo."
        )
        mock_broadcast.reset_mock()

        # ── Invocación 3: PO envía CONFIRMACION ───────────────────────────────────
        await graph.ainvoke(
            Command(resume={"tipo": "CONFIRMACION", "payload": {}}),
            config,
        )

        broadcast_tipos_3 = [
            c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list
        ]
        assert "COMPRENSION_LISTA" in broadcast_tipos_3, (
            f"CONFIRMACION debe emitir COMPRENSION_LISTA (Fase 1). Eventos: {broadcast_tipos_3}\n"
            "FALLA ESPERADA hasta implementar T035 (elaborar_comprension) y T037 (persistir_se_comp)."
        )
        assert "DIAGNOSTICO_LISTO" not in broadcast_tipos_3, (
            "CONFIRMACION no debe re-emitir DIAGNOSTICO_LISTO."
        )


# ---------------------------------------------------------------------------
# Test 2: ABANDONO en el loop de diagnóstico
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_hitl_abandono_en_revision_diagnostico() -> None:
    """DIAGNOSTICO_LISTO → PO envía ABANDONO → GRAFO_TERMINADO_SIN_ARTEFACTOS.

    Este test sí debería pasar con la implementación actual (revisar_diagnostico
    ya maneja ABANDONO → terminar_sin_artefactos).
    """
    global _interrupt_call_count
    _interrupt_call_count = 0

    feature_id = "feat-abandono-post-diag-001"
    se_diag = _make_se_diag(feature_id)
    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value.ainvoke = AsyncMock(return_value=se_diag)

    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_mock_call_tool,
        ),
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm),
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.broadcast",
            new_callable=AsyncMock,
        ) as mock_broadcast,
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.close_feature_connections",
            new_callable=AsyncMock,
        ),
    ):
        from grafo_0.grafo import compile_graph

        checkpointer = MemorySaver()
        graph = compile_graph(checkpointer)
        config = {"configurable": {"thread_id": feature_id}}

        # Invocación 1: genera SE_DIAG → pausa en DIAGNOSTICO_REVISION
        await graph.ainvoke({"feature_id": feature_id}, config)

        broadcast_tipos_1 = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "DIAGNOSTICO_LISTO" in broadcast_tipos_1

        mock_broadcast.reset_mock()

        # PO abandona
        await graph.ainvoke(
            Command(resume={"tipo": "ABANDONO", "payload": {}}),
            config,
        )

        broadcast_tipos_2 = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "GRAFO_TERMINADO_SIN_ARTEFACTOS" in broadcast_tipos_2, (
            f"ABANDONO debe terminar el grafo. Eventos: {broadcast_tipos_2}"
        )


# ---------------------------------------------------------------------------
# Test 3 (T046): dos respuestas simultáneas al mismo interrupt → deduplicación
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Test 4 (T034): HITL correction loop Fase 1
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_hitl_correccion_comprension_aprobacion_grafo_completado() -> None:
    """COMPRENSION_LISTA → CORRECCION → COMPRENSION_ACTUALIZADA → APROBACION → GRAFO_COMPLETADO.

    TDD: Falla hasta que T035, T037, T038, T039, T040, T041, T042 estén implementados.
    """
    global _interrupt_call_count
    _interrupt_call_count = 0

    call_count = 0
    feature_id = "feat-correccion-comp-001"

    from grafo_0.schemas import EvaluacionAlcance, SeComp, SeDiag

    se_diag = SeDiag(
        feature_id=feature_id,
        vaciosDetectados=[],
        supuestosImplicitos=[],
        contradiccionesDetectadas=[],
        evaluacionAlcance=EvaluacionAlcance(
            tipo="FEATURE", justificacion="Alcance bien definido"
        ),
        conflictosADR=[],
    )
    se_comp_v1 = SeComp(
        feature_id=feature_id,
        queSeVaAConstruir="Portal de gestión de facturas con emisión y consulta de CFDI",
        objetivoNegocio="Automatizar la emisión de comprobantes fiscales digitales",
        valorEntregado="Reducción del tiempo de emisión de facturas en un 80%",
        alcance="Módulo de facturación integrado al ERP actual",
        fueraDeAlcance="Módulo de pagos y pasarela de pago externo",
        dependenciasConocidas=[],
    )
    se_comp_v2 = SeComp(
        feature_id=feature_id,
        queSeVaAConstruir=(
            "Portal de gestión de facturas con emisión, consulta y cancelación de CFDI"
        ),
        objetivoNegocio=(
            "Automatizar la emisión y cancelación de comprobantes fiscales según SAT"
        ),
        valorEntregado="Reducción del 80% en emisión con soporte de cancelación incluido",
        alcance="Módulo de facturación con flujo de cancelación integrado al ERP",
        fueraDeAlcance="Módulo de pagos y pasarela de pago externo",
        dependenciasConocidas=[],
        correccionesPO="Incluir flujo de cancelación de CFDI según SAT",
    )

    respuestas_llm = [se_diag, se_comp_v1, se_comp_v2]

    async def _ainvoke_secuencial(messages):
        nonlocal call_count
        result = respuestas_llm[call_count % len(respuestas_llm)]
        call_count += 1
        return result

    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value.ainvoke = _ainvoke_secuencial

    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_mock_call_tool,
        ),
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm),
        # Patches for modules that don't exist yet (T035, T039) → TDD red phase
        patch("grafo_0.nodos.elaborar_comprension.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.nodos.aplicar_corr_comp.AzureChatOpenAI", return_value=mock_llm),
        patch(
            "grafo_0.servicios.cliente_interno.señalizar_estado_elicitando",
            new_callable=AsyncMock,
        ),
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.broadcast",
            new_callable=AsyncMock,
        ) as mock_broadcast,
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.close_feature_connections",
            new_callable=AsyncMock,
        ),
    ):
        from grafo_0.grafo import compile_graph

        checkpointer = MemorySaver()
        graph = compile_graph(checkpointer)
        config = {"configurable": {"thread_id": feature_id}}

        # ── Invocación 1: diagnóstico ──────────────────────────────────────────
        await graph.ainvoke({"feature_id": feature_id}, config)
        mock_broadcast.reset_mock()

        # ── Invocación 2: CONFIRMACION → COMPRENSION_LISTA ────────────────────
        await graph.ainvoke(
            Command(resume={"tipo": "CONFIRMACION", "payload": {}}),
            config,
        )

        tipos_2 = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "COMPRENSION_LISTA" in tipos_2, (
            f"CONFIRMACION debe emitir COMPRENSION_LISTA. Eventos: {tipos_2}\n"
            "FALLA ESPERADA hasta T035/T037/T042."
        )
        mock_broadcast.reset_mock()

        # ── Invocación 3: CORRECCION → COMPRENSION_ACTUALIZADA ────────────────
        await graph.ainvoke(
            Command(resume={
                "tipo": "CORRECCION",
                "payload": {"correcciones": "Incluir flujo de cancelación de CFDI según SAT"},
            }),
            config,
        )

        tipos_3 = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "COMPRENSION_ACTUALIZADA" in tipos_3, (
            f"CORRECCION Fase 1 debe emitir COMPRENSION_ACTUALIZADA. Eventos: {tipos_3}\n"
            "FALLA ESPERADA hasta T038/T039/T042."
        )
        assert "GRAFO_COMPLETADO" not in tipos_3, "CORRECCION no debe terminar el grafo."
        mock_broadcast.reset_mock()

        # ── Invocación 4: APROBACION → GRAFO_COMPLETADO ───────────────────────
        await graph.ainvoke(
            Command(resume={"tipo": "APROBACION", "payload": {}}),
            config,
        )

        tipos_4 = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "GRAFO_COMPLETADO" in tipos_4, (
            f"APROBACION debe emitir GRAFO_COMPLETADO. Eventos: {tipos_4}\n"
            "FALLA ESPERADA hasta T040/T041/T042."
        )


# ---------------------------------------------------------------------------
# Test 5 (T034): ABANDONO en Fase 1
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_hitl_abandono_en_revision_comprension() -> None:
    """COMPRENSION_LISTA → ABANDONO → GRAFO_TERMINADO_SIN_ARTEFACTOS.

    TDD: Falla hasta T038/T042.
    """
    global _interrupt_call_count
    _interrupt_call_count = 0

    call_count = 0
    feature_id = "feat-abandono-comp-001"

    from grafo_0.schemas import EvaluacionAlcance, SeComp, SeDiag

    se_diag = SeDiag(
        feature_id=feature_id,
        vaciosDetectados=[],
        supuestosImplicitos=[],
        contradiccionesDetectadas=[],
        evaluacionAlcance=EvaluacionAlcance(tipo="FEATURE", justificacion="Alcance bien definido y acotado"),
        conflictosADR=[],
    )
    se_comp = SeComp(
        feature_id=feature_id,
        queSeVaAConstruir="Sistema de gestión de pedidos con trazabilidad en tiempo real",
        objetivoNegocio="Reducir los errores de preparación de pedidos en un 70%",
        valorEntregado="Trazabilidad completa de cada pedido desde recepción hasta entrega",
        alcance="Módulo de pedidos del sistema de distribución",
        fueraDeAlcance="Módulo de facturación y gestión de clientes",
        dependenciasConocidas=[],
    )

    respuestas_llm = [se_diag, se_comp]

    async def _ainvoke(messages):
        nonlocal call_count
        result = respuestas_llm[call_count % len(respuestas_llm)]
        call_count += 1
        return result

    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value.ainvoke = _ainvoke

    with (
        patch(
            "grafo_0.herramientas.mcp_cliente.mcp_client.call_tool",
            new_callable=AsyncMock,
            side_effect=_mock_call_tool,
        ),
        patch("grafo_0.nodos.analizar_idea.AzureChatOpenAI", return_value=mock_llm),
        patch("grafo_0.nodos.elaborar_comprension.AzureChatOpenAI", return_value=mock_llm),
        patch(
            "grafo_0.servicios.cliente_interno.señalizar_estado_elicitando",
            new_callable=AsyncMock,
        ),
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.broadcast",
            new_callable=AsyncMock,
        ) as mock_broadcast,
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.close_feature_connections",
            new_callable=AsyncMock,
        ),
    ):
        from grafo_0.grafo import compile_graph

        checkpointer = MemorySaver()
        graph = compile_graph(checkpointer)
        config = {"configurable": {"thread_id": feature_id}}

        await graph.ainvoke({"feature_id": feature_id}, config)
        mock_broadcast.reset_mock()

        # CONFIRMACION → COMPRENSION_LISTA
        await graph.ainvoke(
            Command(resume={"tipo": "CONFIRMACION", "payload": {}}),
            config,
        )
        mock_broadcast.reset_mock()

        # ABANDONO en Fase 1
        await graph.ainvoke(
            Command(resume={"tipo": "ABANDONO", "payload": {}}),
            config,
        )

        tipos = [c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list]
        assert "GRAFO_TERMINADO_SIN_ARTEFACTOS" in tipos, (
            f"ABANDONO en Fase 1 debe terminar el grafo. Eventos: {tipos}\n"
            "FALLA ESPERADA hasta T038/T042."
        )


# ---------------------------------------------------------------------------
# Deduplication test (keep at end — uses separate interrupt UUID)
# ---------------------------------------------------------------------------

DEDUP_INTERRUPT_UUID = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"


@pytest.mark.asyncio
async def test_hitl_duplicate_response_deduplication() -> None:
    """Dos POSTs simultáneos al mismo interrupt_id → primero ACEPTADO, segundo DUPLICADO_IGNORADO.

    Verifica FR-024: primera-en-llegar-gana.
    Prueba el endpoint HITL directamente (no el grafo completo).
    """
    import asyncio

    # Mock MCP: marcar_procesado devuelve True la primera vez, False la segunda
    call_count = 0

    async def _mock_marcar(interrupt_id: str) -> bool:
        nonlocal call_count
        call_count += 1
        return call_count == 1  # True primera vez, False la segunda

    async def _mock_leer_activo(feature_id: str):
        return {"interrupt_id": DEDUP_INTERRUPT_UUID, "tipo": "DIAGNOSTICO_REVISION"}

    with (
        # Patch where the names are used (post-import binding in hitl.py)
        patch(
            "grafo_0.routers.hitl.marcar_procesado",
            new_callable=AsyncMock,
            side_effect=_mock_marcar,
        ),
        patch(
            "grafo_0.routers.hitl.leer_interrupt_activo",
            new_callable=AsyncMock,
            side_effect=_mock_leer_activo,
        ),
        patch(
            "grafo_0.servicios.lanzador.reanudar_grafo_0",
            new_callable=AsyncMock,
        ),
        patch(
            "grafo_0.transporte.ws_manager.ws_manager.broadcast",
            new_callable=AsyncMock,
        ) as mock_broadcast,
    ):
        from httpx import ASGITransport, AsyncClient

        from grafo_0.app import create_app

        app = create_app()
        body = {
            "interrupt_id": DEDUP_INTERRUPT_UUID,
            "tipo": "CONFIRMACION",
            "payload": {},
        }

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp1, resp2 = await asyncio.gather(
                client.post("/features/feat-dedup-001/hitl/responder", json=body),
                client.post("/features/feat-dedup-001/hitl/responder", json=body),
            )

        statuses = {resp1.json()["status"], resp2.json()["status"]}
        assert "ACEPTADO" in statuses, f"Al menos uno debe ser ACEPTADO: {statuses}"
        assert "DUPLICADO_IGNORADO" in statuses, (
            f"El segundo debe ser DUPLICADO_IGNORADO: {statuses}"
        )

        broadcast_tipos = [
            c.args[1].tipo_evento.value for c in mock_broadcast.call_args_list
        ]
        assert "RESPUESTA_DUPLICADA_IGNORADA" in broadcast_tipos, (
            f"Debe emitir RESPUESTA_DUPLICADA_IGNORADA. Eventos: {broadcast_tipos}"
        )
