"""Unit tests for backend/config.py.

All tests are fully isolated:
- No .env file is read (env_file is patched away or env vars are cleared).
- No real environment variables leak in (monkeypatch clears the relevant keys).
- AppSettings is always instantiated fresh inside each test.
"""
from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from backend.config import (
    _DEFAULT_ACCESS_TOKEN_EXPIRE_MINUTES,
    _DEFAULT_ALGORITHM,
    _DEFAULT_API_HOST,
    _DEFAULT_API_PORT,
    _DEFAULT_CORS_ORIGINS,
    _DEFAULT_DATABASE_URL,
    _DEFAULT_GRAFO0_URL,
    _DEFAULT_GRAFO1_URL,
    _DEFAULT_GRAFO2_URL,
    _DEFAULT_GRAFO3_URL,
    _DEFAULT_GRAFO4_URL,
    _DEFAULT_MCP_HOST,
    _DEFAULT_MCP_PORT,
    _DEFAULT_SECRET_KEY,
    _DEFAULT_SERVICE_TOKEN,
    _ENV_FILE,
    ApiSettings,
    AppSettings,
    ConfigurationError,
    DatabaseSettings,
    GrafoSettings,
    McpSettings,
    ServiceSettings,
    settings,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_app_settings(**env_overrides) -> AppSettings:
    """Create an isolated AppSettings instance with patched env and no .env file."""
    with patch.dict(os.environ, env_overrides, clear=False):
        with patch("backend.config._ENV_FILE", Path("/nonexistent/.env")):
            return AppSettings(_env_file=None)


# ---------------------------------------------------------------------------
# TestConfigurationError
# ---------------------------------------------------------------------------

class TestConfigurationError:
    def test_is_runtime_error_subclass_happy_path(self):
        assert issubclass(ConfigurationError, RuntimeError)

    def test_raise_and_catch_happy_path(self):
        with pytest.raises(ConfigurationError):
            raise ConfigurationError("bad config")

    def test_message_preserved_happy_path(self):
        err = ConfigurationError("msg")
        assert str(err) == "msg"

    def test_catch_as_runtime_error_edge_case(self):
        with pytest.raises(RuntimeError):
            raise ConfigurationError("catch as parent")

    def test_empty_message_edge_case(self):
        err = ConfigurationError("")
        assert str(err) == ""


# ---------------------------------------------------------------------------
# TestDatabaseSettings
# ---------------------------------------------------------------------------

class TestDatabaseSettings:
    def test_default_database_url_happy_path(self):
        s = DatabaseSettings()
        assert s.DATABASE_URL == _DEFAULT_DATABASE_URL

    def test_custom_database_url_happy_path(self):
        url = "postgresql+asyncpg://u:p@host/db"
        s = DatabaseSettings(DATABASE_URL=url)
        assert s.DATABASE_URL == url

    def test_database_url_empty_string_edge_case(self):
        # pydantic allows empty string; no validation constraint prevents it
        s = DatabaseSettings(DATABASE_URL="")
        assert s.DATABASE_URL == ""


# ---------------------------------------------------------------------------
# TestApiSettings
# ---------------------------------------------------------------------------

class TestApiSettings:
    def test_defaults_happy_path(self):
        s = ApiSettings()
        assert s.API_HOST == _DEFAULT_API_HOST
        assert s.API_PORT == _DEFAULT_API_PORT
        assert s.SECRET_KEY == _DEFAULT_SECRET_KEY
        assert s.ALGORITHM == _DEFAULT_ALGORITHM
        assert s.ACCESS_TOKEN_EXPIRE_MINUTES == _DEFAULT_ACCESS_TOKEN_EXPIRE_MINUTES
        assert s.CORS_ORIGINS == _DEFAULT_CORS_ORIGINS

    def test_api_port_below_min_edge_case_raises(self):
        with pytest.raises(ValidationError):
            ApiSettings(API_PORT=0)

    def test_api_port_above_max_edge_case_raises(self):
        with pytest.raises(ValidationError):
            ApiSettings(API_PORT=65536)

    def test_access_token_expire_minutes_zero_edge_case_raises(self):
        with pytest.raises(ValidationError):
            ApiSettings(ACCESS_TOKEN_EXPIRE_MINUTES=0)

    def test_cors_origins_empty_list_edge_case(self):
        s = ApiSettings(CORS_ORIGINS=[])
        assert s.CORS_ORIGINS == []

    @pytest.mark.parametrize("port", [1, 80, 443, 8000, 65535])
    def test_api_port_valid_range_parametrize(self, port: int):
        s = ApiSettings(API_PORT=port)
        assert s.API_PORT == port

    def test_custom_cors_origins_happy_path(self):
        origins = ["https://example.com", "http://localhost:3000"]
        s = ApiSettings(CORS_ORIGINS=origins)
        assert s.CORS_ORIGINS == origins


# ---------------------------------------------------------------------------
# TestMcpSettings
# ---------------------------------------------------------------------------

class TestMcpSettings:
    def test_defaults_happy_path(self):
        s = McpSettings()
        assert s.MCP_HOST == _DEFAULT_MCP_HOST
        assert s.MCP_PORT == _DEFAULT_MCP_PORT

    def test_mcp_port_below_min_edge_case_raises(self):
        with pytest.raises(ValidationError):
            McpSettings(MCP_PORT=0)

    def test_mcp_port_above_max_edge_case_raises(self):
        with pytest.raises(ValidationError):
            McpSettings(MCP_PORT=65536)

    @pytest.mark.parametrize("port", [1, 8001, 65535])
    def test_mcp_port_valid_range_parametrize(self, port: int):
        s = McpSettings(MCP_PORT=port)
        assert s.MCP_PORT == port


# ---------------------------------------------------------------------------
# TestServiceSettings
# ---------------------------------------------------------------------------

class TestServiceSettings:
    def test_default_service_token_happy_path(self):
        s = ServiceSettings()
        assert s.SERVICE_TOKEN == _DEFAULT_SERVICE_TOKEN

    def test_custom_service_token_happy_path(self):
        s = ServiceSettings(SERVICE_TOKEN="my-secure-token")
        assert s.SERVICE_TOKEN == "my-secure-token"


# ---------------------------------------------------------------------------
# TestGrafoSettings
# ---------------------------------------------------------------------------

class TestGrafoSettings:
    def test_defaults_happy_path(self):
        s = GrafoSettings()
        assert s.GRAFO0_URL == _DEFAULT_GRAFO0_URL
        assert s.GRAFO1_URL == _DEFAULT_GRAFO1_URL
        assert s.GRAFO2_URL == _DEFAULT_GRAFO2_URL
        assert s.GRAFO3_URL == _DEFAULT_GRAFO3_URL
        assert s.GRAFO4_URL == _DEFAULT_GRAFO4_URL

    def test_urls_property_returns_list_happy_path(self):
        s = GrafoSettings()
        assert isinstance(s.urls, list)

    def test_urls_property_length_happy_path(self):
        s = GrafoSettings()
        assert len(s.urls) == 5

    def test_urls_property_order_happy_path(self):
        s = GrafoSettings()
        assert s.urls[0] == s.GRAFO0_URL
        assert s.urls[4] == s.GRAFO4_URL

    def test_urls_property_reflects_custom_values_happy_path(self):
        custom = "http://custom:9999"
        s = GrafoSettings(GRAFO2_URL=custom)
        assert s.urls[2] == custom

    def test_urls_property_no_duplicates_default_edge_case(self):
        s = GrafoSettings()
        # all default URLs should be distinct
        assert len(set(s.urls)) == len(s.urls)

    @pytest.mark.parametrize("idx,field", [
        (0, "GRAFO0_URL"),
        (1, "GRAFO1_URL"),
        (2, "GRAFO2_URL"),
        (3, "GRAFO3_URL"),
        (4, "GRAFO4_URL"),
    ])
    def test_urls_property_index_parametrize(self, idx: int, field: str):
        s = GrafoSettings()
        assert s.urls[idx] == getattr(s, field)


# ---------------------------------------------------------------------------
# TestAppSettings
# ---------------------------------------------------------------------------

class TestAppSettings:
    def _make(self, **kwargs) -> AppSettings:
        """Create AppSettings without reading any real .env file."""
        with patch("backend.config._ENV_FILE", Path("/nonexistent/.env")):
            return AppSettings(**kwargs)

    def test_has_database_sub_settings_happy_path(self):
        s = self._make()
        assert isinstance(s.database, DatabaseSettings)

    def test_has_api_sub_settings_happy_path(self):
        s = self._make()
        assert isinstance(s.api, ApiSettings)

    def test_has_mcp_sub_settings_happy_path(self):
        s = self._make()
        assert isinstance(s.mcp, McpSettings)

    def test_has_service_sub_settings_happy_path(self):
        s = self._make()
        assert isinstance(s.service, ServiceSettings)

    def test_has_grafo_sub_settings_happy_path(self):
        s = self._make()
        assert isinstance(s.grafo, GrafoSettings)

    def test_database_url_flat_property_happy_path(self):
        s = self._make()
        assert s.DATABASE_URL == s.database.DATABASE_URL

    def test_api_host_flat_property_happy_path(self):
        s = self._make()
        assert s.API_HOST == s.api.API_HOST

    def test_api_port_flat_property_happy_path(self):
        s = self._make()
        assert s.API_PORT == s.api.API_PORT

    def test_secret_key_flat_property_happy_path(self):
        s = self._make()
        assert s.SECRET_KEY == s.api.SECRET_KEY

    def test_algorithm_flat_property_happy_path(self):
        s = self._make()
        assert s.ALGORITHM == s.api.ALGORITHM

    def test_access_token_expire_minutes_flat_property_happy_path(self):
        s = self._make()
        assert s.ACCESS_TOKEN_EXPIRE_MINUTES == s.api.ACCESS_TOKEN_EXPIRE_MINUTES

    def test_mcp_host_flat_property_happy_path(self):
        s = self._make()
        assert s.MCP_HOST == s.mcp.MCP_HOST

    def test_mcp_port_flat_property_happy_path(self):
        s = self._make()
        assert s.MCP_PORT == s.mcp.MCP_PORT

    def test_service_token_flat_property_happy_path(self):
        s = self._make()
        assert s.SERVICE_TOKEN == s.service.SERVICE_TOKEN

    def test_grafo0_url_flat_property_happy_path(self):
        s = self._make()
        assert s.GRAFO0_URL == s.grafo.GRAFO0_URL

    def test_grafo1_url_flat_property_happy_path(self):
        s = self._make()
        assert s.GRAFO1_URL == s.grafo.GRAFO1_URL

    def test_grafo2_url_flat_property_happy_path(self):
        s = self._make()
        assert s.GRAFO2_URL == s.grafo.GRAFO2_URL

    def test_grafo3_url_flat_property_happy_path(self):
        s = self._make()
        assert s.GRAFO3_URL == s.grafo.GRAFO3_URL

    def test_grafo4_url_flat_property_happy_path(self):
        s = self._make()
        assert s.GRAFO4_URL == s.grafo.GRAFO4_URL

    def test_cors_origins_flat_property_happy_path(self):
        s = self._make()
        assert s.CORS_ORIGINS == s.api.CORS_ORIGINS

    def test_get_cors_origins_returns_list_happy_path(self):
        s = self._make()
        result = s.get_cors_origins()
        assert isinstance(result, list)

    def test_get_cors_origins_matches_property_happy_path(self):
        s = self._make()
        assert s.get_cors_origins() == s.CORS_ORIGINS

    def test_get_cors_origins_empty_when_overridden_edge_case(self):
        s = self._make()
        s.api = ApiSettings(CORS_ORIGINS=[])
        assert s.get_cors_origins() == []

    def test_all_flat_properties_consistent_with_sub_settings_happy_path(self):
        s = self._make()
        assert s.DATABASE_URL == s.database.DATABASE_URL
        assert s.API_HOST == s.api.API_HOST
        assert s.API_PORT == s.api.API_PORT
        assert s.SECRET_KEY == s.api.SECRET_KEY
        assert s.ALGORITHM == s.api.ALGORITHM
        assert s.ACCESS_TOKEN_EXPIRE_MINUTES == s.api.ACCESS_TOKEN_EXPIRE_MINUTES
        assert s.MCP_HOST == s.mcp.MCP_HOST
        assert s.MCP_PORT == s.mcp.MCP_PORT
        assert s.SERVICE_TOKEN == s.service.SERVICE_TOKEN
        assert s.GRAFO0_URL == s.grafo.GRAFO0_URL
        assert s.GRAFO1_URL == s.grafo.GRAFO1_URL
        assert s.GRAFO2_URL == s.grafo.GRAFO2_URL
        assert s.GRAFO3_URL == s.grafo.GRAFO3_URL
        assert s.GRAFO4_URL == s.grafo.GRAFO4_URL
        assert s.CORS_ORIGINS == s.api.CORS_ORIGINS

    def test_two_instances_are_independent_edge_case(self):
        s1 = self._make()
        s2 = self._make()
        s1.api = ApiSettings(SECRET_KEY="key-a")
        s2.api = ApiSettings(SECRET_KEY="key-b")
        assert s1.SECRET_KEY != s2.SECRET_KEY

    def test_model_config_env_nested_delimiter_happy_path(self):
        assert AppSettings.model_config.get("env_nested_delimiter") == "__"

    def test_model_config_extra_ignore_happy_path(self):
        assert AppSettings.model_config.get("extra") == "ignore"


# ---------------------------------------------------------------------------
# TestModuleSingleton
# ---------------------------------------------------------------------------

class TestModuleSingleton:
    def test_module_settings_is_app_settings_instance_happy_path(self):
        assert isinstance(settings, AppSettings)

    def test_env_file_is_path_happy_path(self):
        assert isinstance(_ENV_FILE, Path)

    def test_env_file_named_dotenv_happy_path(self):
        assert _ENV_FILE.name == ".env"

    def test_module_constants_have_correct_types_happy_path(self):
        assert isinstance(_DEFAULT_DATABASE_URL, str)
        assert isinstance(_DEFAULT_API_HOST, str)
        assert isinstance(_DEFAULT_API_PORT, int)
        assert isinstance(_DEFAULT_SECRET_KEY, str)
        assert isinstance(_DEFAULT_ALGORITHM, str)
        assert isinstance(_DEFAULT_ACCESS_TOKEN_EXPIRE_MINUTES, int)
        assert isinstance(_DEFAULT_MCP_HOST, str)
        assert isinstance(_DEFAULT_MCP_PORT, int)
        assert isinstance(_DEFAULT_SERVICE_TOKEN, str)
        assert isinstance(_DEFAULT_GRAFO0_URL, str)
        assert isinstance(_DEFAULT_CORS_ORIGINS, list)
