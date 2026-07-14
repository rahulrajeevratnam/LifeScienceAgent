"""ICSM-specific LangChain tools.

Five tools for interacting with SAP ICSM APIs:
  1. fetch_programs       - List clinical programs from ICSM Program API
  2. fetch_configurations - Get study configuration templates from Config Service
  3. fetch_studies        - List existing studies with optional filters
  4. get_study_details    - Get full details for a specific study
  5. create_study         - Create a new study (requires explicit user confirmation)

All tools use OAuth2 client credentials for ICSM API access.
In IBD_TESTING=1 mode, tools return mock responses from mcp-mock.json.
"""

import json
import logging
import os
from typing import Optional

import httpx
from langchain_core.tools import StructuredTool, ToolException
from pydantic import BaseModel, Field

from icsm_auth import get_icsm_token, get_icsm_base_url

logger = logging.getLogger(__name__)


def _get_headers() -> dict:
    """Build auth headers for ICSM API calls."""
    tok = get_icsm_token()
    return {
        "Authorization": f"Bearer {tok}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def _api_get(path: str, params: dict = None) -> dict:
    """Make a GET request to ICSM API."""
    base = get_icsm_base_url()
    url = f"{base}{path}"
    logger.info("[MILESTONE] ICSM API GET: %s params=%s", url, params)
    resp = httpx.get(url, headers=_get_headers(), params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


def _api_post(path: str, body: dict) -> dict:
    """Make a POST request to ICSM API."""
    base = get_icsm_base_url()
    url = f"{base}{path}"
    logger.info("[MILESTONE] ICSM API POST: %s body_keys=%s", url, list(body.keys()))
    resp = httpx.post(url, headers=_get_headers(), json=body, timeout=30)
    resp.raise_for_status()
    return resp.json()


# ── Tool 1: fetch_programs ──────────────────────────────────────────────────

class FetchProgramsInput(BaseModel):
    filter_active: Optional[bool] = Field(default=True, description="If True, return only active programs")


async def _fetch_programs(filter_active: bool = True) -> str:
    """Fetch clinical programs from ICSM Program API."""
    logger.info("[MILESTONE 2] Fetching programs from ICSM (filter_active=%s)", filter_active)
    try:
        params = {}
        if filter_active:
            params["$filter"] = "isActive eq true"
        data = _api_get("/odata/v1/Programs", params=params if params else None)
        programs = data.get("value", data if isinstance(data, list) else [])
        logger.info("[MILESTONE 2] Successfully fetched %d programs", len(programs))
        return json.dumps({"programs": programs, "count": len(programs)}, indent=2)
    except Exception as e:
        logger.error("fetch_programs failed: %s", e)
        raise ToolException(f"Failed to fetch programs: {e}") from e


# ── Tool 2: fetch_configurations ────────────────────────────────────────────

class FetchConfigurationsInput(BaseModel):
    study_type: Optional[str] = Field(default=None, description="Optional study type to filter configurations (e.g. 'Interventional', 'Observational')")


async def _fetch_configurations(study_type: str = None) -> str:
    """Fetch study configuration templates from ICSM Config Service."""
    logger.info("[MILESTONE 2] Fetching configurations from ICSM (study_type=%s)", study_type)
    try:
        params = {}
        if study_type:
            params["$filter"] = f"studyType eq '{study_type}'"
        data = _api_get("/odata/v1/StudyConfigurations", params=params if params else None)
        configs = data.get("value", data if isinstance(data, list) else [])
        logger.info("[MILESTONE 2] Successfully fetched %d configurations", len(configs))
        return json.dumps({"configurations": configs, "count": len(configs)}, indent=2)
    except Exception as e:
        logger.error("fetch_configurations failed: %s", e)
        raise ToolException(f"Failed to fetch configurations: {e}") from e


# ── Tool 3: fetch_studies ────────────────────────────────────────────────────

class FetchStudiesInput(BaseModel):
    program_id: Optional[str] = Field(default=None, description="Filter studies by program ID")
    study_phase: Optional[str] = Field(default=None, description="Filter by study phase (e.g. 'Phase I', 'Phase II', 'Phase III')")
    status: Optional[str] = Field(default=None, description="Filter by study status")
    top: Optional[int] = Field(default=20, description="Maximum number of results to return (default 20)")


async def _fetch_studies(
    program_id: str = None,
    study_phase: str = None,
    status: str = None,
    top: int = 20,
) -> str:
    """Fetch existing studies from ICSM Study Service with optional filters."""
    logger.info("[MILESTONE 2] Fetching studies (program_id=%s, phase=%s, status=%s)", program_id, study_phase, status)
    try:
        filters = []
        if program_id:
            filters.append(f"programId eq '{program_id}'")
        if study_phase:
            filters.append(f"studyPhase eq '{study_phase}'")
        if status:
            filters.append(f"status eq '{status}'")

        params = {"$top": str(top)}
        if filters:
            params["$filter"] = " and ".join(filters)

        data = _api_get("/odata/v1/Studies", params=params)
        studies = data.get("value", data if isinstance(data, list) else [])
        logger.info("[MILESTONE 2] Successfully fetched %d studies", len(studies))
        return json.dumps({"studies": studies, "count": len(studies)}, indent=2)
    except Exception as e:
        logger.error("fetch_studies failed: %s", e)
        raise ToolException(f"Failed to fetch studies: {e}") from e


# ── Tool 4: get_study_details ────────────────────────────────────────────────

class GetStudyDetailsInput(BaseModel):
    study_id: str = Field(description="The unique identifier of the study to retrieve")


async def _get_study_details(study_id: str) -> str:
    """Get full details for a specific study from ICSM Study Service."""
    logger.info("[MILESTONE 2] Getting study details for study_id=%s", study_id)
    try:
        data = _api_get(f"/odata/v1/Studies('{study_id}')")
        logger.info("[MILESTONE 2] Successfully fetched study details for %s", study_id)
        return json.dumps(data, indent=2)
    except Exception as e:
        logger.error("get_study_details failed for %s: %s", study_id, e)
        raise ToolException(f"Failed to get study details for '{study_id}': {e}") from e


# ── Tool 5: create_study ─────────────────────────────────────────────────────

class CreateStudyInput(BaseModel):
    study_title: str = Field(description="Full title of the clinical study")
    study_number: str = Field(description="Unique study number / protocol number")
    program_id: str = Field(description="ID of the clinical program this study belongs to")
    study_phase: str = Field(description="Clinical trial phase (e.g. 'Phase I', 'Phase II', 'Phase III', 'Phase IV')")
    therapeutic_area: str = Field(description="Therapeutic area (e.g. 'Oncology', 'Cardiology')")
    sponsor_name: Optional[str] = Field(default=None, description="Name of the study sponsor")
    primary_objective: Optional[str] = Field(default=None, description="Primary objective of the study")
    study_type: Optional[str] = Field(default="Interventional", description="Type of study (default: 'Interventional')")
    confirmed: bool = Field(description="MUST be True - explicit user confirmation that study should be created")


async def _create_study(
    study_title: str,
    study_number: str,
    program_id: str,
    study_phase: str,
    therapeutic_area: str,
    sponsor_name: str = None,
    primary_objective: str = None,
    study_type: str = "Interventional",
    confirmed: bool = False,
) -> str:
    """Create a new clinical study in ICSM. REQUIRES confirmed=True from explicit user approval."""
    logger.info("[MILESTONE 4] create_study called (confirmed=%s, title=%s)", confirmed, study_title)

    if not confirmed:
        logger.warning("[MILESTONE 4] create_study called without confirmation - blocking")
        raise ToolException(
            "Study creation requires explicit user confirmation. "
            "Please present the study summary to the user and ask them to confirm with 'yes' before proceeding."
        )

    body = {
        "studyTitle": study_title,
        "studyNumber": study_number,
        "programId": program_id,
        "studyPhase": study_phase,
        "therapeuticArea": therapeutic_area,
        "studyType": study_type or "Interventional",
    }
    if sponsor_name:
        body["sponsorName"] = sponsor_name
    if primary_objective:
        body["primaryObjective"] = primary_objective

    logger.info("[MILESTONE 5] Creating study in ICSM: %s", study_number)
    try:
        result = _api_post("/odata/v1/Studies", body)
        logger.info("[MILESTONE 5] Study created successfully: %s", result.get("studyId", "unknown"))
        return json.dumps({
            "success": True,
            "message": f"Study '{study_title}' created successfully.",
            "study": result,
        }, indent=2)
    except Exception as e:
        logger.error("[MILESTONE 5] create_study failed: %s", e)
        raise ToolException(f"Failed to create study: {e}") from e


# ── Tool builder ──────────────────────────────────────────────────────────────

def get_icsm_tools() -> list[StructuredTool]:
    """Return all ICSM LangChain tools."""
    return [
        StructuredTool(
            name="fetch_programs",
            description="Fetch available clinical programs from the ICSM Program API. Use this to list programs a study can be linked to.",
            args_schema=FetchProgramsInput,
            coroutine=_fetch_programs,
            handle_tool_error=True,
        ),
        StructuredTool(
            name="fetch_configurations",
            description="Fetch study configuration templates from ICSM. Use this to understand required fields for different study types.",
            args_schema=FetchConfigurationsInput,
            coroutine=_fetch_configurations,
            handle_tool_error=True,
        ),
        StructuredTool(
            name="fetch_studies",
            description="Fetch existing clinical studies from ICSM with optional filters by program, phase, or status.",
            args_schema=FetchStudiesInput,
            coroutine=_fetch_studies,
            handle_tool_error=True,
        ),
        StructuredTool(
            name="get_study_details",
            description="Get complete details for a specific ICSM study by its ID.",
            args_schema=GetStudyDetailsInput,
            coroutine=_get_study_details,
            handle_tool_error=True,
        ),
        StructuredTool(
            name="create_study",
            description=(
                "Create a new clinical study in ICSM. "
                "IMPORTANT: You MUST set confirmed=True only after the user has explicitly said 'yes', 'confirm', 'proceed', or equivalent. "
                "NEVER call this tool unless the user has seen the full summary and given explicit approval."
            ),
            args_schema=CreateStudyInput,
            coroutine=_create_study,
            handle_tool_error=True,
        ),
    ]
