"""Tests unitarios para validar_contenido — T013.

15+ casos cubriendo:
- Texto vacío → INVALIDO
- Saludos / texto sin significado → INVALIDO
- Ideas vagas de software → VALIDO
- Texto corto con verbo técnico → VALIDO
- Casos borde (puntuación, repetición, etc.)

Los tests deben FALLAR antes de la implementación (TDD).
"""
from __future__ import annotations

# La importación falla si el módulo no existe todavía (FAIL esperado en TDD)
from grafo_0.nodos.validar_contenido import es_contenido_invalido_determinista


class TestContenidoInvalido:
    """Casos donde la capa determinista debe retornar True (INVALIDO)."""

    def test_titulo_vacio(self) -> None:
        assert es_contenido_invalido_determinista("", "descripción válida de software") is True

    def test_descripcion_vacia(self) -> None:
        assert es_contenido_invalido_determinista("Título válido", "") is True

    def test_titulo_muy_corto(self) -> None:
        """Título menor a 3 caracteres → inválido."""
        assert es_contenido_invalido_determinista("AB", "descripción de software válida") is True

    def test_descripcion_muy_corta(self) -> None:
        """Descripción menor a 10 caracteres → inválido."""
        assert es_contenido_invalido_determinista("Portal web", "corto") is True

    def test_solo_puntuacion(self) -> None:
        """Solo puntuación → inválido."""
        assert es_contenido_invalido_determinista("...", "!!!???") is True

    def test_repeticion_caracteres_titulo(self) -> None:
        """Repetición de mismo caracter 5+ veces → inválido."""
        assert es_contenido_invalido_determinista("aaaaaaa", "descripción de algo válido") is True

    def test_saludo_hola(self) -> None:
        """Saludo 'hola' con descripción corta → inválido."""
        assert es_contenido_invalido_determinista("hola", "esto es una prueba") is True

    def test_saludo_buenos_dias(self) -> None:
        """Saludo 'buenos días' con descripción corta → inválido."""
        assert es_contenido_invalido_determinista("buenos días", "prueba corta") is True

    def test_saludo_hello(self) -> None:
        """Saludo 'hello' en inglés con descripción corta → inválido."""
        assert es_contenido_invalido_determinista("hello", "testing only") is True

    def test_saludo_ok(self) -> None:
        """'ok' como título con descripción corta → inválido."""
        assert es_contenido_invalido_determinista("ok", "algo corto") is True

    def test_ambos_vacios(self) -> None:
        """Ambos campos vacíos → inválido."""
        assert es_contenido_invalido_determinista("", "") is True

    def test_solo_espacios(self) -> None:
        """Solo espacios en blanco → inválido."""
        assert es_contenido_invalido_determinista("   ", "          ") is True

    def test_solo_numeros_sin_contexto(self) -> None:
        """Solo números en el título → inválido (puntuación/dígitos sin letras)."""
        assert es_contenido_invalido_determinista("123456", "789012345") is True


class TestContenidoValido:
    """Casos donde la capa determinista debe retornar False (VALIDO)."""

    def test_feature_portal_facturas(self) -> None:
        """Feature típica con título y descripción claros → válido."""
        assert (
            es_contenido_invalido_determinista(
                "Portal de autogestión de facturas",
                "Permitir al cliente descargar, visualizar y disputar facturas desde la web.",
            )
            is False
        )

    def test_feature_notificaciones(self) -> None:
        """Feature de notificaciones → válido."""
        assert (
            es_contenido_invalido_determinista(
                "Sistema de notificaciones push",
                "Enviar notificaciones en tiempo real a los usuarios sobre el estado de sus pedidos.",
            )
            is False
        )

    def test_idea_vaga_pero_de_software(self) -> None:
        """Idea vaga pero reconociblemente de software → válido (LLM decide)."""
        assert (
            es_contenido_invalido_determinista(
                "Mejorar el dashboard",
                "Queremos hacer mejoras en el panel de control principal de la aplicación.",
            )
            is False
        )

    def test_texto_corto_con_verbo_tecnico(self) -> None:
        """Texto corto pero con verbo técnico (migrar, implementar) → válido."""
        assert (
            es_contenido_invalido_determinista(
                "Migrar autenticación",
                "Migrar el sistema de autenticación actual a OAuth 2.0 con JWT.",
            )
            is False
        )

    def test_feature_en_ingles(self) -> None:
        """Feature en inglés → válido (el sistema es bilingüe)."""
        assert (
            es_contenido_invalido_determinista(
                "User profile management",
                "Allow users to update their profile information including avatar and bio.",
            )
            is False
        )

    def test_saludo_con_descripcion_larga(self) -> None:
        """Saludo como título pero con descripción larga y técnica → válido por descripción."""
        assert (
            es_contenido_invalido_determinista(
                "hola",
                "Implementar módulo de exportación de datos en formato CSV para reportes mensuales de ventas.",
            )
            is False
        )

    def test_titulo_corto_pero_descripcion_completa(self) -> None:
        """Título de exactamente 3 chars con descripción completa → válido."""
        assert (
            es_contenido_invalido_determinista(
                "API",
                "Crear una API REST para gestionar el inventario de productos en tiempo real.",
            )
            is False
        )
