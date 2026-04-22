"""Nodo 3: validar_contenido — clasificador determinista de contenido.

Dos capas:
1. Reglas hard (sin LLM): regex + heurísticas
2. LLM clasificador (fallback solo si capa 1 pasa)

Popula contenido_valido: bool en el estado.
La arista condicional usa este bool — no delega routing al LLM (Art. III).
"""
from __future__ import annotations

import re
from typing import Any

import structlog

from grafo_0.estado import Grafo0Estado

logger = structlog.get_logger(__name__)

# Palabras clave de saludos que indican contenido claramente inválido
_PALABRAS_INVALIDAS = frozenset({
    "hola", "buenos días", "buenas", "hello", "gracias", "ok", "okay",
    "test", "testing", "prueba", "hola mundo", "buenas noches", "buenas tardes",
})

# Verbos técnicos que indican idea de software (reduce falsos negativos)
_VERBOS_TECNICOS = frozenset({
    "migrar", "implementar", "desarrollar", "crear", "construir", "integrar",
    "refactorizar", "optimizar", "agregar", "añadir", "mejorar", "automatizar",
    "migrate", "implement", "develop", "create", "build", "integrate",
    "refactor", "optimize", "add", "improve", "automate",
})


def es_contenido_invalido_determinista(titulo: str, descripcion: str) -> bool:
    """Capa determinista de validación de contenido.

    Retorna True si el contenido ES inválido (no puede ser analizado).
    Retorna False si el contenido PUEDE ser una idea de software.

    Reglas (en orden de evaluación):
    1. Longitud mínima: título ≥ 3 chars, descripción ≥ 10 chars (tras strip)
    2. Solo puntuación/símbolos sin letras
    3. Repetición de mismo caracter 5+ veces en el título
    4. Solo dígitos sin letras (123456, etc.)
    5. Saludo conocido como título con descripción corta (< 20 chars)
    6. Excepción: descripción larga (≥ 20 chars) supera el filtro de saludo
    7. Excepción: título con verbo técnico nunca es inválido por esta capa
    """
    t = titulo.strip()
    d = descripcion.strip()

    # Regla 1: longitud mínima
    if len(t) < 3 or len(d) < 10:
        return True

    # Excepción: si la descripción tiene un verbo técnico, es válido
    desc_lower = d.lower()
    titulo_lower = t.lower()
    if any(verbo in titulo_lower or verbo in desc_lower for verbo in _VERBOS_TECNICOS):
        return False

    # Regla 2: solo puntuación/símbolos (sin letras ni dígitos en el conjunto t+d)
    texto_combinado = t + d
    if re.fullmatch(r"[^\w]+", texto_combinado):
        return True

    # Regla 3: repetición de mismo caracter 5+ veces en el título (aaaaaaa, !!!!!)
    if re.fullmatch(r"(.)\1{4,}", t.lower()):
        return True

    # Regla 4: solo dígitos en el título (sin letras)
    if re.fullmatch(r"\d+", t):
        return True

    # Regla 5: saludo conocido como título
    if titulo_lower in _PALABRAS_INVALIDAS:
        # Excepción: descripción larga (≥ 20 chars) supera el filtro de saludo
        return not len(d) >= 20

    return False


async def validar_contenido(estado: Grafo0Estado) -> dict[str, Any]:
    """Nodo LangGraph: valida el contenido de la feature.

    Aplica clasificación determinista. Si pasa, puede invocar LLM clasificador
    como señal secundaria. El routing del grafo usa contenido_valido: bool.
    """
    feature_id = estado["feature_id"]
    titulo = estado.get("titulo_idea", "")
    descripcion = estado.get("descripcion_idea", "")

    log = logger.bind(feature_id=feature_id, grafo="grafo_0", nodo="validar_contenido")
    log.info("validar_contenido.INICIADO")

    # Capa 1: determinista
    es_invalido = es_contenido_invalido_determinista(titulo, descripcion)

    if es_invalido:
        log.info("validar_contenido.COMPLETADO", contenido_valido=False, capa="determinista")
        return {"contenido_valido": False, "fase_actual": "PRE_VALIDACION"}

    # Capa 2: LLM clasificador (fallback — si falla, asumir válido para no bloquear al PO)
    try:
        contenido_valido = await _clasificar_con_llm(titulo, descripcion)
    except Exception as exc:
        log.warning("validar_contenido.llm_fallo_fallback_valido", error=str(exc))
        contenido_valido = True  # Fallback conservador: no bloquear al PO por error técnico

    log.info("validar_contenido.COMPLETADO", contenido_valido=contenido_valido, capa="llm")
    return {"contenido_valido": contenido_valido, "fase_actual": "PRE_VALIDACION"}


async def _clasificar_con_llm(titulo: str, descripcion: str) -> bool:
    """Llamada binaria al LLM para clasificar si el contenido es una idea de software.

    Retorna True si es válido (es una idea de software), False si no lo es.
    Si el LLM falla, el caller hace fallback a True.
    """
    from langchain_openai import AzureChatOpenAI

    from grafo_0.config import get_settings

    settings = get_settings()
    llm = AzureChatOpenAI(
        azure_deployment=settings.azure_openai_deployment,
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,  # type: ignore[arg-type]
        api_version=settings.openai_api_version,
        temperature=0,
    )

    prompt = (
        f"Determina si el siguiente contenido corresponde a una idea de desarrollo de software. "
        f"Responde SOLO con 'VALIDO' o 'INVALIDO'.\n\n"
        f"Título: {titulo}\n"
        f"Descripción: {descripcion}\n\n"
        f"Respuesta:"
    )

    from langchain_core.messages import HumanMessage

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    answer = str(response.content).strip().upper()
    return answer.startswith("VALIDO")
