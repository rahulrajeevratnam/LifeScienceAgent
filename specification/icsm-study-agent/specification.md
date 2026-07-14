# Specification: icsm-study-agent

> **Guidelines**: Read [guidelines.md](../guidelines.md) and [guidelines-agent.md](../guidelines-agent.md) before executing ANY tasks below. Follow all constraints described there throughout execution.

## Basic Setup

- [ ] Read `product-requirements-document.md` and `intent.md` for full context before starting
- [ ] Bootstrap agent code in `assets/icsm-study-agent/` using skill `sap-agent-bootstrap`
- [ ] Install dependencies, validate the agent starts and responds at `/.well-known/agent.json`

---

## OAuth2 Authentication Module

- [ ] Create `assets/icsm-study-agent/app/icsm_auth.py` — OAuth2 client credentials token handler:
  - Reads `ICSM_TOKEN_URL`, `ICSM_CLIENT_ID`, `ICSM_CLIENT_SECRET` from environment variables
  - Fetches a bearer token via POST to the token URL with `grant_type=client_credentials`
  - Caches the token in memory with expiry tracking (refresh 60 seconds before expiry)
  - Exposes a single async function `get_access_token() -> str`
  - Never logs the token value or the client secret

---

## MCP Tool Setup (API Integration)

- [ ] Check if `mcp-translation-file` skill is available in this environment
  - If available: invoke `mcp-translation-file` skill for each API spec file in `specification/icsm-study-agent/api-specs/`:
    - `clinical-study.json` → ORD ID: `sap.icsm:apiResource:SAP_ICSM_StudyService:v1`
    - `clinical-program.json` → ORD ID: `sap.icsm:apiResource:ProgramAPIV1:v1`
    - `clinical-study-config.json` → ORD ID: `sap.icsm:apiResource:SAP_ICSM_ConfigService:v1`
    - If spec files are missing (expired downloads), use the API hub link: https://api.sap.com/api/SAP_ICSM_StudyService/overview to re-download or work from ORD IDs directly
  - If NOT available: log `[MCP-SKILL] mcp-translation-file unavailable — agent will use direct REST calls via icsm_auth.py` and proceed
- [ ] Invoke `setup-solution` skill to register any generated MCP server assets
- [ ] Wire MCP tool loading in `agent.py` using `get_mcp_tools()` from `mcp_tools.py`
- [ ] Add MCP server dependencies to `assets/icsm-study-agent/asset.yaml` under `requires`:
  - name: `icsm-study-service-mcp`, kind: `mcp-server`, ordId: `sap.icsm:apiResource:SAP_ICSM_StudyService:v1`
  - name: `icsm-program-api-mcp`, kind: `mcp-server`, ordId: `sap.icsm:apiResource:ProgramAPIV1:v1`
  - name: `icsm-config-service-mcp`, kind: `mcp-server`, ordId: `sap.icsm:apiResource:SAP_ICSM_ConfigService:v1`

---

## Agent Tools Implementation

> All tool implementations go in `assets/icsm-study-agent/app/tools/`. Each tool must be a standalone async Python function with a clear docstring.

### Tool: `fetch_programs`
- [ ] Create `assets/icsm-study-agent/app/tools/fetch_programs.py`
- [ ] Input: optional filter string (e.g. program name fragment)
- [ ] Action: calls Program API GET `/Programs` via MCP tool; sets `$top=100`
- [ ] Returns: list of programs with ID and name
- [ ] Handles empty result with a clear message

### Tool: `fetch_configurations`
- [ ] Create `assets/icsm-study-agent/app/tools/fetch_configurations.py`
- [ ] Input: configuration type (e.g. `StudyTypes`, `TherapeuticAreas`, `Phases`)
- [ ] Action: calls Config Service GET `/Configurations` or specific entity via MCP tool; sets `$top=100`
- [ ] Returns: structured list of configuration values (ID + label)
- [ ] Caches results within the session to avoid redundant API calls

### Tool: `fetch_studies`
- [ ] Create `assets/icsm-study-agent/app/tools/fetch_studies.py`
- [ ] Input: optional filter (study ID, program ID, study name, or status)
- [ ] Action: calls Study Service GET `/Studies` with appropriate `$filter`; sets `$top=100`
- [ ] Returns: list of matching studies with key fields (ID, name, type, status, program)
- [ ] Informs user when the 100-record limit is applied

### Tool: `get_study_details`
- [ ] Create `assets/icsm-study-agent/app/tools/get_study_details.py`
- [ ] Input: study ID (required)
- [ ] Action: calls Study Service GET `/Studies('{StudyID}')` via MCP tool
- [ ] Returns: full study record as structured data
- [ ] Returns clear error message if study ID not found (404)

### Tool: `create_study`
- [ ] Create `assets/icsm-study-agent/app/tools/create_study.py`
- [ ] Input: complete study payload dict (all mandatory fields populated)
- [ ] Action: calls Study Service POST `/Studies` via MCP tool
- [ ] Returns: created study ID and confirmation message on success (201)
- [ ] On error: returns structured error with HTTP status and ICSM error message
- [ ] **NEVER call this tool without prior explicit user confirmation in the conversation**

---

## Runtime Skill: Study Creation Guide

- [ ] Create `assets/icsm-study-agent/app/skills/study-creation-guide/SKILL.md` with:
  - Frontmatter: `name: study-creation-guide`, `description: Step-by-step guide for collecting mandatory fields per ICSM study type`
  - Body: list of mandatory fields per study type (e.g. Phase I, Phase II, Phase III, Observational), with field names, types, descriptions, and which are mandatory vs optional
  - Include the confirmation step instructions: always show full field summary and ask "Shall I create this study?" before calling `create_study`

---

## Agent System Prompt & Behaviour

- [ ] Update `@prompt_section` in `assets/icsm-study-agent/app/agent.py` with:
  - Role: "You are the ICSM Study Assistant for SAP Intelligent Clinical Supply Management for Planning."
  - Capabilities: guide study creation, fetch master data, answer queries about existing studies
  - **Must-have instruction**: "Before creating a study, always present a complete summary of all fields to the user and wait for explicit confirmation ('yes', 'confirm', 'proceed') before calling the create_study tool."
  - **Must-have instruction**: "Never ask the user for data you can fetch from ICSM. Always call fetch_programs and fetch_configurations before collecting user input."
  - **Must-have instruction**: "Set `$top` to a maximum of 100 on every tool call that supports pagination. Inform the user if results are limited."
  - **Must-have instruction**: "Never hallucinate study IDs, program names, or configuration values. Always fetch from the system."
  - Load the `study-creation-guide` runtime skill for mandatory field logic

---

## Intent Classification Logic

- [ ] Implement intent classification in `assets/icsm-study-agent/app/agent.py`:
  - **Create intent**: user wants to create a new study → trigger guided creation flow
  - **Query intent**: user asks about existing studies, programs, or configurations → trigger fetch flow
  - **Ambiguous**: user intent unclear → ask one clarifying question before proceeding

---

## Guided Study Creation Flow

- [ ] Implement the multi-step creation flow in `assets/icsm-study-agent/app/agent.py`:
  1. Classify intent as "create"
  2. Emit `M1.achieved: user intent captured — classified as create`
  3. Call `fetch_programs` and `fetch_configurations` (StudyTypes, TherapeuticAreas, Phases)
  4. Emit `M2.achieved: master data fetched — [N] programs, [N] study types retrieved` or `M2.missed: ...`
  5. Load `study-creation-guide` skill to determine mandatory fields for the stated study type
  6. Present pre-fetched options (programs, types, phases) to user; ask only for fields not available from the system
  7. Collect all mandatory fields conversationally across turns
  8. Emit `M3.achieved: all mandatory fields collected for study type [type]` when complete
  9. Present full field summary to user and await explicit confirmation
  10. On confirmation: call `create_study` tool
  11. Emit `M4.achieved: study created successfully — study ID [id]` or `M4.missed: ...`
  12. Return confirmation message with new study ID

---

## Data Query Flow

- [ ] Implement the query flow in `assets/icsm-study-agent/app/agent.py`:
  1. Classify intent as "query"
  2. Emit `M1.achieved: user intent captured — classified as query`
  3. Determine query type: study list, study detail, program list, configuration list
  4. Call appropriate fetch tool (`fetch_studies`, `get_study_details`, `fetch_programs`, `fetch_configurations`)
  5. Emit `M5.achieved: query answered — [N] records returned` or `M5.missed: ...`
  6. Return structured, readable response

---

## Business Step Instrumentation

- [ ] Verify all 5 milestones emit structured log statements in `assets/icsm-study-agent/app/agent.py`:
  - `M1.achieved: user intent captured — classified as [create|query]`
  - `M1.missed: intent classification failed — user input was empty or unrecognisable`
  - `M2.achieved: master data fetched — [N] programs, [N] config values retrieved`
  - `M2.missed: master data retrieval failed — proceeding with manual input fallback`
  - `M3.achieved: all mandatory fields collected for study type [type]`
  - `M3.missed: mandatory field collection incomplete — user did not provide required data`
  - `M4.achieved: study created successfully — study ID [id]`
  - `M4.missed: study creation failed — API returned [status_code]: [error_message]`
  - `M5.achieved: query answered — [N] records returned for [query_summary]`
  - `M5.missed: query returned no results or API call failed for [query_summary]`
- [ ] Add OpenTelemetry spans: extract business logic from `stream()` into `_run_agent()` async helper; instrument `_run_agent()` with `@tracer.start_as_current_span("icsm_study_agent")`
- [ ] Verify `auto_instrument()` is called at top of `main.py` before any AI framework imports

---

## MCP Mock Configuration

- [ ] After MCP server assets are created, invoke `mcp-mock-config` skill to generate `mcp-mock.json`
- [ ] Verify `mcp-mock.json` exists in `assets/icsm-study-agent/` before running any tests

---

## Testing

- [ ] Install test dependencies: `pip install -r requirements-test.txt` from `assets/icsm-study-agent/`
- [ ] Write unit test for `fetch_programs` tool → `assets/icsm-study-agent/tests/test_fetch_programs.py`; run immediately
- [ ] Write unit test for `fetch_configurations` tool → `assets/icsm-study-agent/tests/test_fetch_configurations.py`; run immediately
- [ ] Write unit test for `fetch_studies` tool → `assets/icsm-study-agent/tests/test_fetch_studies.py`; run immediately
- [ ] Write unit test for `get_study_details` tool → `assets/icsm-study-agent/tests/test_get_study_details.py`; run immediately
- [ ] Write unit test for `create_study` tool → `assets/icsm-study-agent/tests/test_create_study.py`; run immediately
- [ ] Write integration test for full guided creation flow (mock LLM + mock MCP) → `assets/icsm-study-agent/tests/test_integration_create_study.py`; run immediately
- [ ] Write integration test for full query flow → `assets/icsm-study-agent/tests/test_integration_query.py`; run immediately
- [ ] Run `pytest` from `assets/icsm-study-agent/` (no args) — fix any failures before proceeding
- [ ] Verify coverage ≥ 70%; add tests if below threshold
- [ ] Verify `grep -c "^@agent_model\|^@agent_config\|^@prompt_section" assets/icsm-study-agent/app/agent.py` returns exactly `3`
- [ ] Run final `pytest` from `assets/icsm-study-agent/` (no args) to produce `test_report.json`
- [ ] Verify `test_report.json` exists at `assets/icsm-study-agent/test_report.json`

---

## Cleanup

- [ ] Delete the template runtime skill: `rm -rf assets/icsm-study-agent/app/skills/template-skill/`
- [ ] Verify no hardcoded credentials in any source file
- [ ] Verify all environment variables are read from `os.environ`, never from `.env` files
