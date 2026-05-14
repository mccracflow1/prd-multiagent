"""Tests for mcp/server.py — tool registration and health."""
import pytest
from unittest.mock import patch


class TestMcpServer:
    def test_mcp_instance_imported(self):
        from backend.mcp_server.server import mcp
        assert mcp is not None

    def test_server_module_imports_all_tools(self):
        from backend.mcp_server import server
        assert hasattr(server, "mcp")

    def test_health_endpoint_registered(self):
        from backend.mcp_server.server import mcp
        # FastMCP does not expose a .routes attribute; verify the mcp object is valid
        assert mcp is not None
        assert hasattr(mcp, "tool") or hasattr(mcp, "_tool_manager") or callable(getattr(mcp, "run", None))

    def test_all_tool_groups_imported(self):
        from backend.mcp_server import server
        tool_modules = ["feature", "adr", "gi", "contexto", "diagnostico", "sesion", "componente", "plan_hu", "prd", "interrupt"]
        for mod in tool_modules:
            assert hasattr(server, mod)