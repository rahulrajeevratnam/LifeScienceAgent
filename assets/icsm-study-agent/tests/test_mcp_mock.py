"""Tests for mcp_tools mock mode, icsm_auth helpers, and util functions."""
import json
import os
import sys
import time
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

os.environ["IBD_TESTING"] = "1"
APP_DIR = str(Path(__file__).parent.parent / "app")
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)


# ── icsm_auth tests ───────────────────────────────────────────────────────────

class TestIcsmAuth:
    def setup_method(self):
        import icsm_auth
        # Reset token cache before each test
        icsm_auth._token_cache["access_token"] = None
        icsm_auth._token_cache["expires_at"] = 0.0

    def test_get_icsm_token_raises_when_env_missing(self):
        env_backup = {}
        for k in ["ICSM_TOKEN_URL", "ICSM_CLIENT_ID", "ICSM_CLIENT_SECRET"]:
            env_backup[k] = os.environ.pop(k, None)
        try:
            import icsm_auth
            icsm_auth._token_cache["access_token"] = None
            with pytest.raises(EnvironmentError, match="Missing required env vars"):
                icsm_auth.get_icsm_token()
        finally:
            for k, v in env_backup.items():
                if v is not None:
                    os.environ[k] = v

    def test_get_icsm_token_uses_cache(self):
        import icsm_auth
        icsm_auth._token_cache["access_token"] = "cached-token"
        icsm_auth._token_cache["expires_at"] = time.time() + 3600
        result = icsm_auth.get_icsm_token()
        assert result == "cached-token"

    def test_get_icsm_token_fetches_new_when_expired(self):
        import icsm_auth
        icsm_auth._token_cache["access_token"] = "expired-token"
        icsm_auth._token_cache["expires_at"] = time.time() - 100

        os.environ["ICSM_TOKEN_URL"] = "https://mock.example.com/token"
        os.environ["ICSM_CLIENT_ID"] = "mock-client-id"
        os.environ["ICSM_CLIENT_SECRET"] = "mock-secret"

        with patch("httpx.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.json.return_value = {"access_token": "new-token", "expires_in": 3600}
            mock_resp.raise_for_status = MagicMock()
            mock_post.return_value = mock_resp
            result = icsm_auth.get_icsm_token()
            assert result == "new-token"

    def test_get_icsm_base_url_raises_when_missing(self):
        env_backup = os.environ.pop("ICSM_BASE_URL", None)
        try:
            import icsm_auth
            with pytest.raises(EnvironmentError, match="ICSM_BASE_URL"):
                icsm_auth.get_icsm_base_url()
        finally:
            if env_backup:
                os.environ["ICSM_BASE_URL"] = env_backup

    def test_get_icsm_base_url_strips_trailing_slash(self):
        os.environ["ICSM_BASE_URL"] = "https://icsm.example.com/"
        import icsm_auth
        result = icsm_auth.get_icsm_base_url()
        assert not result.endswith("/")
        assert result == "https://icsm.example.com"


# ── mcp_tools mock mode tests ────────────────────────────────────────────────

class TestMcpToolsMockMode:
    @pytest.mark.asyncio
    async def test_get_mcp_tools_returns_mock_tools_in_testing_mode(self, tmp_path):
        mock_json = {
            "servers": {
                "test-server": {
                    "tools": {
                        "test_tool": {
                            "description": "A test tool",
                            "input_schema": {
                                "type": "object",
                                "properties": {
                                    "param1": {"type": "string", "description": "A param"}
                                },
                                "required": ["param1"]
                            },
                            "mock_response": {"result": "mock-value"}
                        }
                    }
                }
            }
        }
        import mcp_tools
        orig_mock_file = mcp_tools._MOCK_FILE
        mock_file = tmp_path / "mcp-mock.json"
        mock_file.write_text(json.dumps(mock_json))
        mcp_tools._MOCK_FILE = mock_file
        try:
            tools = await mcp_tools.get_mcp_tools(user_token=None)
            assert len(tools) == 1
            assert tools[0].name == "test_tool"
        finally:
            mcp_tools._MOCK_FILE = orig_mock_file

    @pytest.mark.asyncio
    async def test_get_mcp_tools_returns_empty_when_mock_file_missing(self):
        import mcp_tools
        orig_mock_file = mcp_tools._MOCK_FILE
        mcp_tools._MOCK_FILE = Path("/nonexistent/mcp-mock.json")
        try:
            tools = await mcp_tools.get_mcp_tools(user_token=None)
            assert tools == []
        finally:
            mcp_tools._MOCK_FILE = orig_mock_file

    def test_set_and_get_user_token(self):
        import mcp_tools
        mcp_tools.set_user_token("test-token-xyz")
        assert mcp_tools.get_user_token() == "test-token-xyz"
        mcp_tools.set_user_token(None)
        assert mcp_tools.get_user_token() is None

    @pytest.mark.asyncio
    async def test_mock_tool_coroutine_returns_json_string(self, tmp_path):
        mock_json = {
            "servers": {
                "s": {
                    "tools": {
                        "my_tool": {
                            "description": "desc",
                            "input_schema": {"type": "object", "properties": {}},
                            "mock_response": {"foo": "bar"}
                        }
                    }
                }
            }
        }
        import mcp_tools
        orig = mcp_tools._MOCK_FILE
        f = tmp_path / "mcp-mock.json"
        f.write_text(json.dumps(mock_json))
        mcp_tools._MOCK_FILE = f
        try:
            tools = await mcp_tools.get_mcp_tools(user_token=None)
            result = await tools[0].coroutine()
            assert json.loads(result) == {"foo": "bar"}
        finally:
            mcp_tools._MOCK_FILE = orig


# ── util tests ───────────────────────────────────────────────────────────────

class TestUtil:
    def test_enhance_tool_description_with_fragment_name(self):
        from util import enhance_tool_description
        tool = MagicMock()
        tool.fragment_name = "my-server"
        tool.description = "Get data"
        result = enhance_tool_description(tool)
        assert result == "[my-server] Get data"

    def test_enhance_tool_description_uses_server_name_fallback(self):
        from util import enhance_tool_description
        tool = MagicMock(spec=["server_name", "description"])
        tool.server_name = "fallback-server"
        tool.description = "Some desc"
        result = enhance_tool_description(tool)
        assert "fallback-server" in result

    def test_enhance_tool_description_none_tool(self):
        from util import enhance_tool_description
        result = enhance_tool_description(None)
        assert result == ""

    def test_enhance_tool_name_simple_server(self):
        from util import enhance_tool_name
        tool = MagicMock()
        tool.server_name = "simple-server"
        tool.name = "my_tool"
        result = enhance_tool_name(tool)
        assert result == "simple-server__my_tool"

    def test_enhance_tool_name_namespaced_server(self):
        from util import enhance_tool_name
        tool = MagicMock()
        tool.server_name = "sap.mcpbuilder:apiResource:cost-center:v1"
        tool.name = "list_cost_centers"
        result = enhance_tool_name(tool)
        assert "cost-center" in result
        assert "list_cost_centers" in result

    def test_enhance_tool_name_truncation(self):
        from util import enhance_tool_name
        tool = MagicMock()
        tool.server_name = "a" * 60
        tool.name = "b" * 20
        result = enhance_tool_name(tool)
        assert len(result) <= 64

    def test_enhance_tool_name_none_tool(self):
        from util import enhance_tool_name
        result = enhance_tool_name(None)
        assert result == ""

    @pytest.mark.asyncio
    async def test_call_mcp_tool_with_retry_raises_value_error_for_none_tool(self):
        from util import call_mcp_tool_with_retry
        mock_client = MagicMock()
        with pytest.raises(ValueError, match="cannot be None"):
            await call_mcp_tool_with_retry(mock_client, None)

    @pytest.mark.asyncio
    async def test_call_mcp_tool_with_retry_success(self):
        from util import call_mcp_tool_with_retry
        mock_client = MagicMock()

        async def async_call_mcp_tool(**kwargs):
            return '{"result": "ok"}'

        mock_client.call_mcp_tool = async_call_mcp_tool

        mock_tool = MagicMock()
        mock_tool.name = "test_tool"

        result = await call_mcp_tool_with_retry(mock_client, mock_tool, key="value")
        assert "ok" in result

    @pytest.mark.asyncio
    async def test_call_mcp_tool_response_truncated(self):
        from util import call_mcp_tool_with_retry, MCP_MAX_RESPONSE_CHARS
        long_response = "x" * (MCP_MAX_RESPONSE_CHARS + 1000)

        mock_client = MagicMock()

        async def async_call(**kwargs):
            return long_response

        mock_client.call_mcp_tool = async_call

        mock_tool = MagicMock()
        mock_tool.name = "big_tool"

        result = await call_mcp_tool_with_retry(mock_client, mock_tool)
        assert "[truncated]" in result

    @pytest.mark.asyncio
    async def test_call_mcp_tool_non_retryable_error_raises_immediately(self):
        import httpx
        from util import call_mcp_tool_with_retry

        mock_client = MagicMock()

        async def fail_with_client_error(**kwargs):
            mock_response = MagicMock()
            mock_response.status_code = 400
            raise httpx.HTTPStatusError("Bad Request", request=MagicMock(), response=mock_response)

        mock_client.call_mcp_tool = fail_with_client_error

        mock_tool = MagicMock()
        mock_tool.name = "bad_tool"

        # Should raise immediately (non-retryable)
        with pytest.raises(Exception):
            await call_mcp_tool_with_retry(mock_client, mock_tool)
