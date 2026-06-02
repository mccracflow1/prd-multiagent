"""Tests for mcp/instance.py — FastMCP singleton."""
import pytest
from unittest.mock import patch


class TestMcpInstance:
    def test_mcp_instance_created(self):
        from backend.mcp_server.instance import mcp
        assert mcp is not None

    def test_mcp_has_name(self):
        from backend.mcp_server.instance import mcp
        assert mcp.name == "botsquad-studio-mcp"

    def test_mcp_has_instructions(self):
        from backend.mcp_server.instance import mcp
        assert mcp.instructions is not None
        assert len(mcp.instructions) > 0