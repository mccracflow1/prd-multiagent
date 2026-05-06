"""
Tests unitarios de servicios.
Equivalente a unitTestServices.cs en .NET.
Usa respx para mockear httpx (análogo a Moq para RestSharp en .NET).
"""

import pytest
import respx
import httpx
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from httpx import AsyncClient, Response

from app.models.schemas import MfaInfoUserModel
from app.services.mfa_service import MfaService
from app.services.jwt_service import JwtTokenService
from app.services.gateway_client import GatewayClient
from app.core.exceptions import UnauthorizedException


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def settings_env(monkeypatch):
    """Configura variables de entorno mínimas para los tests."""
    monkeypatch.setenv("URL_VALIDATE_FORTITOKEN", "https://mfa.internal/validate")
    monkeypatch.setenv("URL_INFO_USER", "https://mfa.internal/userinfo")
    monkeypatch.setenv("GROUPS_APP", "admin,user")
    monkeypatch.setenv("JWT_SECRET_KEY", "test_secret_key_for_unit_tests_32chars!")
    monkeypatch.setenv("JWT_ISSUER", "BotSquad")
    monkeypatch.setenv("JWT_AUDIENCE", "BotSquadStudio")


@pytest.fixture
def jwt_service():
    return JwtTokenService()


@pytest.fixture
def sample_user() -> MfaInfoUserModel:
    return MfaInfoUserModel(
        username="jdoe",
        first_name="John",
        last_name="Doe",
        group=["admin"],
    )


# ── JwtTokenService ───────────────────────────────────────────────────────────

class TestJwtTokenService:
    """Equivalente a las pruebas de JwtTokenService en .NET."""

    def test_generate_token_returns_string(self, settings_env, jwt_service, sample_user):
        token = jwt_service.generate_token(sample_user)
        assert isinstance(token, str)
        assert len(token) > 10

    def test_decode_token_roundtrip(self, settings_env, jwt_service, sample_user):
        token = jwt_service.generate_token(sample_user)
        payload = jwt_service.decode_token(token)
        assert payload["name"] == "jdoe"
        assert "admin" in payload["roles"]

    def test_generate_token_includes_apps(self, settings_env, jwt_service, sample_user):
        token = jwt_service.generate_token(sample_user)
        payload = jwt_service.decode_token(token)
        assert "botsquad_studio" in payload["app"]

    def test_generate_token_raises_without_secret(self, monkeypatch, sample_user):
        monkeypatch.setenv("JWT_SECRET_KEY", "")
        from importlib import reload
        import app.core.config as cfg
        cfg.get_settings.cache_clear()
        svc = JwtTokenService()
        with pytest.raises(ValueError, match="JWT SecretKey"):
            svc.generate_token(sample_user)
        cfg.get_settings.cache_clear()


# ── MfaService ────────────────────────────────────────────────────────────────

class TestMfaService:
    """
    Equivalente a contingencyModel_ReturnsSuccess_WhenValidConditions()
    y contingencyModelCatch() en .NET.
    """

    @pytest.mark.asyncio
    @respx.mock
    async def test_validate_mfa_token_success(self, settings_env):
        respx.get("https://mfa.internal/validate").mock(return_value=Response(200))
        async with httpx.AsyncClient(verify=False) as client:
            svc = MfaService(client)
            await svc.validate_mfa_token("fake-fortitoken", "client-id")

    @pytest.mark.asyncio
    @respx.mock
    async def test_validate_mfa_token_raises_on_non_200(self, settings_env):
        respx.get("https://mfa.internal/validate").mock(return_value=Response(401, text="Unauthorized"))
        async with httpx.AsyncClient(verify=False) as client:
            svc = MfaService(client)
            with pytest.raises(UnauthorizedException):
                await svc.validate_mfa_token("bad-token", "client-id")

    @pytest.mark.asyncio
    @respx.mock
    async def test_get_user_info_returns_model(self, settings_env):
        payload = {
            "username": "jdoe",
            "group": ["admin"],
            "First name": "John",
            "Last name": "Doe",
        }
        respx.get("https://mfa.internal/userinfo").mock(
            return_value=Response(200, json=payload)
        )
        async with httpx.AsyncClient(verify=False) as client:
            svc = MfaService(client)
            user = await svc.get_user_info("fake-token")
        assert user.username == "jdoe"
        assert user.first_name == "John"

    @pytest.mark.asyncio
    async def test_validate_raises_when_url_not_set(self, monkeypatch):
        monkeypatch.setenv("URL_VALIDATE_FORTITOKEN", "")
        from app.core.config import get_settings
        get_settings.cache_clear()
        async with httpx.AsyncClient(verify=False) as client:
            svc = MfaService(client)
            with pytest.raises(UnauthorizedException, match="URL de validación"):
                await svc.validate_mfa_token("token", "cid")
        get_settings.cache_clear()


# ── GatewayClient ─────────────────────────────────────────────────────────────

class TestGatewayClient:
    """
    Equivalente a contingencyModel_ReturnsSuccess_WhenValidConditions()
    — prueba el orquestador completo con mocks.
    """

    def _make_request(self, headers: dict):
        from starlette.testclient import TestClient as StarletteTestClient
        from app.main import app
        # Usamos el scope ASGI para construir un Request de Starlette
        from starlette.requests import Request
        scope = {
            "type": "http",
            "method": "GET",
            "path": "/mfa-model/token",
            "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
            "query_string": b"",
        }
        return Request(scope)

    @pytest.mark.asyncio
    async def test_returns_401_when_client_id_missing(self, settings_env):
        mfa_mock = AsyncMock(spec=MfaService)
        jwt_mock = MagicMock(spec=JwtTokenService)
        client_svc = GatewayClient(mfa_mock, jwt_mock)
        request = self._make_request({"Authorization-Fortitoken": "tok"})
        result = await client_svc.validate_mfa_and_issue_token(request)
        assert result.code == 401

    @pytest.mark.asyncio
    async def test_returns_401_when_fortitoken_missing(self, settings_env):
        mfa_mock = AsyncMock(spec=MfaService)
        jwt_mock = MagicMock(spec=JwtTokenService)
        client_svc = GatewayClient(mfa_mock, jwt_mock)
        request = self._make_request({"clientId": "cid"})
        result = await client_svc.validate_mfa_and_issue_token(request)
        assert result.code == 401

    @pytest.mark.asyncio
    async def test_returns_200_on_valid_request(self, settings_env, sample_user):
        mfa_mock = AsyncMock(spec=MfaService)
        mfa_mock.validate_mfa_token.return_value = None
        mfa_mock.get_user_info.return_value = sample_user

        jwt_mock = MagicMock(spec=JwtTokenService)
        jwt_mock.generate_token.return_value = "mock-jwt-token"

        client_svc = GatewayClient(mfa_mock, jwt_mock)
        request = self._make_request({
            "clientid": "cid",
            "authorization-fortitoken": "valid-token",
        })
        result = await client_svc.validate_mfa_and_issue_token(request)
        assert result.code == 200
        assert result.message == "Success"

    @pytest.mark.asyncio
    async def test_returns_401_when_group_not_allowed(self, settings_env):
        user_not_in_group = MfaInfoUserModel(
            username="nobody",
            group=["some_other_group"],
        )
        mfa_mock = AsyncMock(spec=MfaService)
        mfa_mock.validate_mfa_token.return_value = None
        mfa_mock.get_user_info.return_value = user_not_in_group

        jwt_mock = MagicMock(spec=JwtTokenService)
        client_svc = GatewayClient(mfa_mock, jwt_mock)
        request = self._make_request({
            "clientid": "cid",
            "authorization-fortitoken": "valid-token",
        })
        result = await client_svc.validate_mfa_and_issue_token(request)
        assert result.code == 401

    @pytest.mark.asyncio
    async def test_returns_500_on_unexpected_exception(self, settings_env):
        mfa_mock = AsyncMock(spec=MfaService)
        mfa_mock.validate_mfa_token.side_effect = Exception("Simulated exception")

        jwt_mock = MagicMock(spec=JwtTokenService)
        client_svc = GatewayClient(mfa_mock, jwt_mock)
        request = self._make_request({
            "clientid": "cid",
            "authorization-fortitoken": "token",
        })
        result = await client_svc.validate_mfa_and_issue_token(request)
        assert result.code == 500


# ── Integration — FastAPI TestClient ─────────────────────────────────────────

class TestSecurityRouter:
    """Pruebas de integración ligeras sobre los endpoints FastAPI."""

    def test_health_endpoint(self):
        from app.main import app
        with TestClient(app) as tc:
            resp = tc.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_auth_me_without_token_returns_403(self):
        from app.main import app
        with TestClient(app) as tc:
            resp = tc.get("/auth/me")
        assert resp.status_code in (401, 403)
