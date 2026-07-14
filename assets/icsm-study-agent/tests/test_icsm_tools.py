"""Unit tests for ICSM tools.

Tests all 5 tools in IBD_TESTING=1 mode using mocked HTTP responses.
"""
import json
import os
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Ensure IBD_TESTING is set (also set by conftest.py, but set here defensively)
os.environ["IBD_TESTING"] = "1"

# Add app/ to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent / "app"))


@pytest.fixture
def mock_token():
    """Mock ICSM token retrieval."""
    with patch("icsm_auth.get_icsm_token", return_value="mock-bearer-token"):
        with patch("icsm_auth.get_icsm_base_url", return_value="https://mock-icsm.example.com"):
            yield


@pytest.fixture
def mock_programs_response():
    return {
        "value": [
            {"programId": "PROG-001", "programName": "Oncology Program", "isActive": True},
            {"programId": "PROG-002", "programName": "Cardiology Program", "isActive": True},
        ]
    }


@pytest.fixture
def mock_configs_response():
    return {
        "value": [
            {
                "configId": "CFG-001",
                "studyType": "Interventional",
                "requiredFields": ["studyTitle", "studyNumber", "programId"],
            }
        ]
    }


@pytest.fixture
def mock_studies_response():
    return {
        "value": [
            {
                "studyId": "STD-001",
                "studyTitle": "Test Study Alpha",
                "studyPhase": "Phase II",
                "status": "Active",
            }
        ]
    }


# ── Test fetch_programs ──────────────────────────────────────────────────────

class TestFetchPrograms:
    @pytest.mark.asyncio
    async def test_fetch_programs_returns_list(self, mock_token, mock_programs_response):
        with patch("httpx.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.json.return_value = mock_programs_response
            mock_resp.raise_for_status = MagicMock()
            mock_get.return_value = mock_resp

            from icsm_tools import _fetch_programs
            result = await _fetch_programs(filter_active=True)

            data = json.loads(result)
            assert "programs" in data
            assert data["count"] == 2
            assert data["programs"][0]["programId"] == "PROG-001"

    @pytest.mark.asyncio
    async def test_fetch_programs_no_filter(self, mock_token, mock_programs_response):
        with patch("httpx.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.json.return_value = mock_programs_response
            mock_resp.raise_for_status = MagicMock()
            mock_get.return_value = mock_resp

            from icsm_tools import _fetch_programs
            result = await _fetch_programs(filter_active=False)

            data = json.loads(result)
            assert data["count"] == 2
            # Verify no filter param was passed
            call_kwargs = mock_get.call_args.kwargs
            assert "params" not in call_kwargs or call_kwargs.get("params") is None

    @pytest.mark.asyncio
    async def test_fetch_programs_api_error_raises_tool_exception(self, mock_token):
        with patch("httpx.get") as mock_get:
            import httpx
            mock_get.side_effect = httpx.HTTPStatusError(
                "500", request=MagicMock(), response=MagicMock(status_code=500)
            )

            from icsm_tools import _fetch_programs
            from langchain_core.tools import ToolException
            with pytest.raises(ToolException):
                await _fetch_programs()


# ── Test fetch_configurations ────────────────────────────────────────────────

class TestFetchConfigurations:
    @pytest.mark.asyncio
    async def test_fetch_configurations_returns_list(self, mock_token, mock_configs_response):
        with patch("httpx.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.json.return_value = mock_configs_response
            mock_resp.raise_for_status = MagicMock()
            mock_get.return_value = mock_resp

            from icsm_tools import _fetch_configurations
            result = await _fetch_configurations()

            data = json.loads(result)
            assert "configurations" in data
            assert data["count"] == 1
            assert data["configurations"][0]["studyType"] == "Interventional"

    @pytest.mark.asyncio
    async def test_fetch_configurations_with_filter(self, mock_token, mock_configs_response):
        with patch("httpx.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.json.return_value = mock_configs_response
            mock_resp.raise_for_status = MagicMock()
            mock_get.return_value = mock_resp

            from icsm_tools import _fetch_configurations
            result = await _fetch_configurations(study_type="Interventional")

            call_kwargs = mock_get.call_args.kwargs
            assert "$filter" in call_kwargs.get("params", {})


# ── Test fetch_studies ────────────────────────────────────────────────────────

class TestFetchStudies:
    @pytest.mark.asyncio
    async def test_fetch_studies_returns_list(self, mock_token, mock_studies_response):
        with patch("httpx.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.json.return_value = mock_studies_response
            mock_resp.raise_for_status = MagicMock()
            mock_get.return_value = mock_resp

            from icsm_tools import _fetch_studies
            result = await _fetch_studies()

            data = json.loads(result)
            assert "studies" in data
            assert data["count"] == 1
            assert data["studies"][0]["studyId"] == "STD-001"

    @pytest.mark.asyncio
    async def test_fetch_studies_with_program_filter(self, mock_token, mock_studies_response):
        with patch("httpx.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.json.return_value = mock_studies_response
            mock_resp.raise_for_status = MagicMock()
            mock_get.return_value = mock_resp

            from icsm_tools import _fetch_studies
            result = await _fetch_studies(program_id="PROG-001")

            call_kwargs = mock_get.call_args.kwargs
            params = call_kwargs.get("params", {})
            assert "PROG-001" in params.get("$filter", "")


# ── Test get_study_details ────────────────────────────────────────────────────

class TestGetStudyDetails:
    @pytest.mark.asyncio
    async def test_get_study_details_returns_data(self, mock_token):
        mock_detail = {
            "studyId": "STD-001",
            "studyTitle": "Detailed Study",
            "studyPhase": "Phase III",
            "status": "Active",
        }
        with patch("httpx.get") as mock_get:
            mock_resp = MagicMock()
            mock_resp.json.return_value = mock_detail
            mock_resp.raise_for_status = MagicMock()
            mock_get.return_value = mock_resp

            from icsm_tools import _get_study_details
            result = await _get_study_details(study_id="STD-001")

            data = json.loads(result)
            assert data["studyId"] == "STD-001"
            assert data["studyTitle"] == "Detailed Study"


# ── Test create_study ─────────────────────────────────────────────────────────

class TestCreateStudy:
    @pytest.mark.asyncio
    async def test_create_study_without_confirmation_raises_exception(self, mock_token):
        """CRITICAL: create_study must raise ToolException when confirmed=False."""
        from icsm_tools import _create_study
        from langchain_core.tools import ToolException

        with pytest.raises(ToolException, match="explicit user confirmation"):
            await _create_study(
                study_title="Test Study",
                study_number="PRO-001",
                program_id="PROG-001",
                study_phase="Phase II",
                therapeutic_area="Oncology",
                confirmed=False,
            )

    @pytest.mark.asyncio
    async def test_create_study_with_confirmation_calls_api(self, mock_token):
        """create_study should call API when confirmed=True."""
        mock_result = {
            "studyId": "STD-NEW-001",
            "studyTitle": "Test Study",
            "status": "Draft",
        }
        with patch("httpx.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.json.return_value = mock_result
            mock_resp.raise_for_status = MagicMock()
            mock_post.return_value = mock_resp

            from icsm_tools import _create_study
            result = await _create_study(
                study_title="Test Study",
                study_number="PRO-001",
                program_id="PROG-001",
                study_phase="Phase II",
                therapeutic_area="Oncology",
                confirmed=True,
            )

            data = json.loads(result)
            assert data["success"] is True
            assert mock_post.called

    @pytest.mark.asyncio
    async def test_create_study_confirmed_false_never_calls_api(self, mock_token):
        """API must NOT be called when confirmed=False."""
        with patch("httpx.post") as mock_post:
            from icsm_tools import _create_study
            from langchain_core.tools import ToolException

            with pytest.raises(ToolException):
                await _create_study(
                    study_title="Test Study",
                    study_number="PRO-001",
                    program_id="PROG-001",
                    study_phase="Phase I",
                    therapeutic_area="Oncology",
                    confirmed=False,
                )

            assert not mock_post.called, "API must NOT be called without confirmation"

    @pytest.mark.asyncio
    async def test_create_study_api_error_raises_tool_exception(self, mock_token):
        with patch("httpx.post") as mock_post:
            import httpx
            mock_post.side_effect = httpx.HTTPStatusError(
                "400", request=MagicMock(), response=MagicMock(status_code=400)
            )

            from icsm_tools import _create_study
            from langchain_core.tools import ToolException

            with pytest.raises(ToolException):
                await _create_study(
                    study_title="Test Study",
                    study_number="PRO-001",
                    program_id="PROG-001",
                    study_phase="Phase II",
                    therapeutic_area="Oncology",
                    confirmed=True,
                )


# ── Integration test: get_icsm_tools returns all 5 tools ────────────────────

class TestGetIcsmTools:
    def test_get_icsm_tools_returns_five_tools(self):
        from icsm_tools import get_icsm_tools
        tools = get_icsm_tools()
        assert len(tools) == 5
        tool_names = {t.name for t in tools}
        assert "fetch_programs" in tool_names
        assert "fetch_configurations" in tool_names
        assert "fetch_studies" in tool_names
        assert "get_study_details" in tool_names
        assert "create_study" in tool_names

    def test_create_study_tool_description_warns_about_confirmation(self):
        from icsm_tools import get_icsm_tools
        tools = get_icsm_tools()
        create_tool = next(t for t in tools if t.name == "create_study")
        assert "confirm" in create_tool.description.lower() or "NEVER" in create_tool.description
