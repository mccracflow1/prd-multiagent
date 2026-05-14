"""Unit tests for backend/api/dependencies.py.

All external I/O (jwt.decode, settings) is mocked so no real tokens
or configuration values are required.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from backend.models.domain import RolUsuario


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_FAKE_SECRET = "test-secret"
_FAKE_ALGO = "HS256"
_FAKE_SERVICE_TOKEN = "svc-tok-abc"
_VALID_PAYLOAD = {"sub": "user-1", "rol": RolUsuario.PO}


def _make_settings(
    secret: str = _FAKE_SECRET,
    algo: str = _FAKE_ALGO,
    service_token: str = _FAKE_SERVICE_TOKEN,
) -> MagicMock:
    s = MagicMock()
    s.SECRET_KEY = secret
    s.ALGORITHM = algo
    s.SERVICE_TOKEN = service_token
    return s


# ---------------------------------------------------------------------------
# _decode_token
# ---------------------------------------------------------------------------


class TestDecodeToken:
    def test_success_returns_payload(self):
        """jwt.decode succeeds → payload dict is returned as-is."""
        with (
            patch("backend.api.dependencies.settings", _make_settings()),
            patch("backend.api.dependencies.jwt") as mock_jwt,
        ):
            mock_jwt.decode.return_value = _VALID_PAYLOAD
            from backend.api.dependencies import _decode_token

            result = _decode_token("mytoken")

        assert result == _VALID_PAYLOAD
        mock_jwt.decode.assert_called_once_with(
            "mytoken", _FAKE_SECRET, algorithms=[_FAKE_ALGO]
        )

    def test_jwt_error_raises_http_401(self):
        """JWTError from jose is converted to HTTPException 401."""
        from jose import JWTError

        with (
            patch("backend.api.dependencies.settings", _make_settings()),
            patch("backend.api.dependencies.jwt") as mock_jwt,
        ):
            mock_jwt.decode.side_effect = JWTError("bad token")
            from backend.api.dependencies import _decode_token

            with pytest.raises(HTTPException) as exc_info:
                _decode_token("badtoken")

        assert exc_info.value.status_code == 401
        assert "inválido" in exc_info.value.detail.lower() or "expirado" in exc_info.value.detail.lower()
        assert exc_info.value.headers == {"WWW-Authenticate": "Bearer"}


# ---------------------------------------------------------------------------
# get_current_user
# ---------------------------------------------------------------------------


class TestGetCurrentUser:
    async def test_empty_string_raises_401(self):
        """No token (empty string from OAuth2 scheme) → 401."""
        from backend.api.dependencies import get_current_user

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(token="")

        assert exc_info.value.status_code == 401
        assert "autenticación" in exc_info.value.detail.lower() or "sin" in exc_info.value.detail.lower()

    async def test_none_token_raises_401(self):
        """None token (oauth2_scheme auto_error=False returns None) → 401."""
        from backend.api.dependencies import get_current_user

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(token=None)  # type: ignore[arg-type]

        assert exc_info.value.status_code == 401

    async def test_valid_token_delegates_to_decode_token(self):
        """A non-empty token is forwarded to _decode_token and its result returned."""
        with (
            patch("backend.api.dependencies.settings", _make_settings()),
            patch("backend.api.dependencies.jwt") as mock_jwt,
        ):
            mock_jwt.decode.return_value = _VALID_PAYLOAD
            from backend.api.dependencies import get_current_user

            result = await get_current_user(token="validtoken")

        assert result == _VALID_PAYLOAD

    async def test_invalid_token_propagates_401_from_decode(self):
        """If _decode_token raises HTTPException 401, get_current_user propagates it."""
        from jose import JWTError

        with (
            patch("backend.api.dependencies.settings", _make_settings()),
            patch("backend.api.dependencies.jwt") as mock_jwt,
        ):
            mock_jwt.decode.side_effect = JWTError("expired")
            from backend.api.dependencies import get_current_user

            with pytest.raises(HTTPException) as exc_info:
                await get_current_user(token="expiredtoken")

        assert exc_info.value.status_code == 401


# ---------------------------------------------------------------------------
# require_po
# ---------------------------------------------------------------------------


class TestRequirePo:
    async def test_po_role_passes(self):
        """User with PO role is allowed through."""
        from backend.api.dependencies import require_po

        user = {"sub": "u1", "rol": RolUsuario.PO}
        result = await require_po(current_user=user)
        assert result is user

    async def test_admin_role_passes(self):
        """User with ADMIN role is also allowed for PO-guarded endpoints."""
        from backend.api.dependencies import require_po

        user = {"sub": "u2", "rol": RolUsuario.ADMIN}
        result = await require_po(current_user=user)
        assert result is user

    async def test_lt_role_raises_403(self):
        """User with LT role is denied with 403."""
        from backend.api.dependencies import require_po

        user = {"sub": "u3", "rol": RolUsuario.LT}
        with pytest.raises(HTTPException) as exc_info:
            await require_po(current_user=user)

        assert exc_info.value.status_code == 403
        assert "po" in exc_info.value.detail.lower()

    async def test_missing_rol_key_raises_403(self):
        """Payload without a 'rol' key is denied."""
        from backend.api.dependencies import require_po

        with pytest.raises(HTTPException) as exc_info:
            await require_po(current_user={"sub": "u4"})

        assert exc_info.value.status_code == 403

    async def test_unknown_role_string_raises_403(self):
        """An arbitrary role string that matches neither PO nor ADMIN is denied."""
        from backend.api.dependencies import require_po

        with pytest.raises(HTTPException) as exc_info:
            await require_po(current_user={"sub": "u5", "rol": "GUEST"})

        assert exc_info.value.status_code == 403


# ---------------------------------------------------------------------------
# require_lt
# ---------------------------------------------------------------------------


class TestRequireLt:
    async def test_lt_role_passes(self):
        """User with LT role is allowed through."""
        from backend.api.dependencies import require_lt

        user = {"sub": "u1", "rol": RolUsuario.LT}
        result = await require_lt(current_user=user)
        assert result is user

    async def test_admin_role_passes(self):
        """User with ADMIN role is also allowed for LT-guarded endpoints."""
        from backend.api.dependencies import require_lt

        user = {"sub": "u2", "rol": RolUsuario.ADMIN}
        result = await require_lt(current_user=user)
        assert result is user

    async def test_po_role_raises_403(self):
        """User with PO role is denied with 403."""
        from backend.api.dependencies import require_lt

        user = {"sub": "u3", "rol": RolUsuario.PO}
        with pytest.raises(HTTPException) as exc_info:
            await require_lt(current_user=user)

        assert exc_info.value.status_code == 403
        assert "lt" in exc_info.value.detail.lower()

    async def test_missing_rol_key_raises_403(self):
        """Payload without a 'rol' key is denied."""
        from backend.api.dependencies import require_lt

        with pytest.raises(HTTPException) as exc_info:
            await require_lt(current_user={"sub": "u4"})

        assert exc_info.value.status_code == 403

    async def test_unknown_role_string_raises_403(self):
        """An arbitrary role string that matches neither LT nor ADMIN is denied."""
        from backend.api.dependencies import require_lt

        with pytest.raises(HTTPException) as exc_info:
            await require_lt(current_user={"sub": "u5", "rol": "VIEWER"})

        assert exc_info.value.status_code == 403


# ---------------------------------------------------------------------------
# verify_service_token
# ---------------------------------------------------------------------------


class TestVerifyServiceToken:
    def test_matching_token_returns_token(self):
        """Correct service token is accepted and echoed back."""
        with patch("backend.api.dependencies.settings", _make_settings()):
            from backend.api.dependencies import verify_service_token

            result = verify_service_token(x_service_token=_FAKE_SERVICE_TOKEN)

        assert result == _FAKE_SERVICE_TOKEN

    def test_wrong_token_raises_401(self):
        """Mismatched service token raises HTTPException 401."""
        with patch("backend.api.dependencies.settings", _make_settings()):
            from backend.api.dependencies import verify_service_token

            with pytest.raises(HTTPException) as exc_info:
                verify_service_token(x_service_token="wrong-token")

        assert exc_info.value.status_code == 401
        assert "inválido" in exc_info.value.detail.lower() or "service" in exc_info.value.detail.lower()

    def test_empty_string_token_raises_401(self):
        """Empty string is also rejected."""
        with patch("backend.api.dependencies.settings", _make_settings()):
            from backend.api.dependencies import verify_service_token

            with pytest.raises(HTTPException) as exc_info:
                verify_service_token(x_service_token="")

        assert exc_info.value.status_code == 401

    def test_close_but_not_equal_token_raises_401(self):
        """A token that is almost correct but differs by one char is rejected."""
        with patch("backend.api.dependencies.settings", _make_settings()):
            from backend.api.dependencies import verify_service_token

            with pytest.raises(HTTPException) as exc_info:
                verify_service_token(x_service_token=_FAKE_SERVICE_TOKEN + "x")

        assert exc_info.value.status_code == 401
