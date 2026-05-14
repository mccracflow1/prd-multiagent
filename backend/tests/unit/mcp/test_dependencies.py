"""Unit tests for api/dependencies.py — FastAPI dependencies."""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException

from backend.models.domain import RolUsuario


class TestDecodeToken(unittest.TestCase):
    @patch("jose.jwt.decode")
    @patch("backend.config.settings")
    def test_decode_token_valido(self, mock_settings, mock_jwt_decode):
        mock_settings.SECRET_KEY = "test-secret"
        mock_settings.ALGORITHM = "HS256"
        mock_jwt_decode.return_value = {"sub": "user123", "rol": "PO"}

        from backend.api.dependencies import _decode_token
        result = _decode_token("valid_token")

        mock_jwt_decode.assert_called_once_with("valid_token", "test-secret", algorithms=["HS256"])
        self.assertEqual(result, {"sub": "user123", "rol": "PO"})

    @patch("jose.jwt.decode")
    @patch("backend.config.settings")
    def test_decode_token_jwt_error(self, mock_settings, mock_jwt_decode):
        from jose import JWTError

        mock_settings.SECRET_KEY = "test-secret"
        mock_settings.ALGORITHM = "HS256"
        mock_jwt_decode.side_effect = JWTError("invalid token")

        from backend.api.dependencies import _decode_token
        with self.assertRaises(HTTPException) as ctx:
            _decode_token("invalid_token")
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertEqual(ctx.exception.detail, "Token inválido o expirado")


class TestGetCurrentUser(unittest.TestCase):
    @patch("backend.api.dependencies._decode_token")
    @pytest.mark.asyncio
    async def test_get_current_user_con_token(self, mock_decode):
        mock_decode.return_value = {"sub": "user123", "rol": "PO"}

        from backend.api.dependencies import get_current_user
        result = await get_current_user(token="valid_token")
        self.assertEqual(result, {"sub": "user123", "rol": "PO"})

    @pytest.mark.asyncio
    async def test_get_current_user_sin_token(self):
        from backend.api.dependencies import get_current_user
        with self.assertRaises(HTTPException) as ctx:
            await get_current_user(token=None)
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertEqual(ctx.exception.detail, "Sin autenticación")


class TestRequirePo(unittest.TestCase):
    @pytest.mark.asyncio
    async def test_require_po_con_po(self):
        from backend.api.dependencies import require_po
        user = {"sub": "user123", "rol": RolUsuario.PO}
        result = await require_po(current_user=user)
        self.assertEqual(result, user)

    @pytest.mark.asyncio
    async def test_require_po_con_admin(self):
        from backend.api.dependencies import require_po
        user = {"sub": "admin123", "rol": RolUsuario.ADMIN}
        result = await require_po(current_user=user)
        self.assertEqual(result, user)

    @pytest.mark.asyncio
    async def test_require_po_con_lt(self):
        from backend.api.dependencies import require_po
        user = {"sub": "lt123", "rol": RolUsuario.LT}
        with self.assertRaises(HTTPException) as ctx:
            await require_po(current_user=user)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertEqual(ctx.exception.detail, "Se requiere rol PO")


class TestRequireLt(unittest.TestCase):
    @pytest.mark.asyncio
    async def test_require_lt_con_lt(self):
        from backend.api.dependencies import require_lt
        user = {"sub": "lt123", "rol": RolUsuario.LT}
        result = await require_lt(current_user=user)
        self.assertEqual(result, user)

    @pytest.mark.asyncio
    async def test_require_lt_con_admin(self):
        from backend.api.dependencies import require_lt
        user = {"sub": "admin123", "rol": RolUsuario.ADMIN}
        result = await require_lt(current_user=user)
        self.assertEqual(result, user)

    @pytest.mark.asyncio
    async def test_require_lt_con_po(self):
        from backend.api.dependencies import require_lt
        user = {"sub": "po123", "rol": RolUsuario.PO}
        with self.assertRaises(HTTPException) as ctx:
            await require_lt(current_user=user)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertEqual(ctx.exception.detail, "Se requiere rol LT")


class TestVerifyServiceToken(unittest.TestCase):
    @patch("backend.api.dependencies.settings")
    def test_verify_service_token_valido(self, mock_settings):
        mock_settings.SERVICE_TOKEN = "valid-service-token"

        from backend.api.dependencies import verify_service_token
        result = verify_service_token("valid-service-token")
        self.assertEqual(result, "valid-service-token")

    @patch("backend.api.dependencies.settings")
    def test_verify_service_token_invalido(self, mock_settings):
        mock_settings.SERVICE_TOKEN = "valid-service-token"

        from backend.api.dependencies import verify_service_token
        with self.assertRaises(HTTPException) as ctx:
            verify_service_token("wrong-token")
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertEqual(ctx.exception.detail, "Service token inválido")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
