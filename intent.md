# ICSM Study Creation AI Agent

SAP Intelligent Clinical Supply Management (ICSM) — AI-powered study creation assistant for Planning

## Business challenge

Clinical supply planners need to create and configure studies in SAP Intelligent Clinical Supply Management (ICSM) for Planning. The current process requires navigating complex forms, knowing which fields are mandatory per study type, and manually looking up master data from the system. An AI agent should guide users through the study creation process by asking for the right data based on the study context, proactively fetching existing master data (programs, configurations, study list) from ICSM, and creating the study via the SAP ICSM Study API.

## Key Milestones

1. **User Intent Captured** — User describes the study they want to create (study type, indication, program, etc.)
2. **Master Data Fetched** — Agent retrieves existing programs, configurations, and related studies from ICSM
3. **Mandatory Data Collected** — Agent identifies and requests all required fields from the user based on study type
4. **Study Created** — Agent submits the study creation request to the ICSM API and confirms success
5. **Study Details Retrieved** — Agent can answer queries about any study or related data from the system on demand

## Business Architecture (RBA)

### End-to-End Process

Plan to Fulfill for Clinical Trials (Life Sciences)

### Process Hierarchy

```
Plan to Fulfill for Clinical Trials (Life Sciences)
└── Plan to Optimize Fulfillment (MTS, life sciences)
    └── Plan clinical trials (life sciences) [BPS-322_005]
        └── Develop clinical study
    └── Plan demand for clinical trials (life sciences) [BPS-338_005]
        └── Develop baseline demand forecast
└── Manage Fulfillment (life sciences)
    └── Manage supply chain data and operations (clinical trials) [BPS-342_005]
        └── Operate supply chain collaboration platform
```

### Summary

The user's challenge maps to the "Plan clinical trials" sub-process within the Plan to Fulfill for Clinical Trials E2E, specifically the "Develop clinical study" activity covered by SAP Intelligent Clinical Supply Management for Planning. An AI agent extends this with conversational guided input and automated master data retrieval via the ICSM Study API.

## Fit Gap Analysis

| Requirement (business) | Standard asset(s) found | API ORD ID | MCP Server ORD ID | MCP Server Version | Gap? | Notes / assumptions |
| ---------------------- | ----------------------- | ---------- | ----------------- | ------------------ | ---- | ------------------- |
| Create clinical study in ICSM | SAP ICSM for Planning — Clinical Trial Supply Management (SC5732) | `sap.icsm:apiResource:SAP_ICSM_StudyService:v1` | — | — | No | API available; no MCP server found — custom REST calls required |
| Fetch existing programs/master data | SAP ICSM for Planning | `sap.icsm:apiResource:ProgramAPIV1:v1` | — | — | No | Program API available for master data lookup |
| Guided mandatory field collection per study type | Not covered by standard product | — | — | — | Yes | AI agent must reason about required fields per study context |
| Fetch study configuration data | SAP ICSM — Configuration Service | `sap.icsm:apiResource:SAP_ICSM_ConfigService:v1` | — | — | No | Config API available for dropdown/reference data |
| Answer queries about existing studies | SAP ICSM Study Service (read) | `sap.icsm:apiResource:SAP_ICSM_StudyService:v1` | — | — | No | GET endpoints on Study API support this |
| Demand planning alignment | SAP IBP — Demand Forecasting for Clinical Trials (SC5721) | — | — | — | Maybe | Out of scope for initial agent; relevant for future extension |

### Key findings
- SAP ICSM for Planning is the confirmed standard product covering clinical study creation and demand planning for trials.
- No MCP servers exist for ICSM APIs — the agent must call REST endpoints directly using OAuth2 client credentials.
- The user has provided live system credentials (token URL, client ID/secret) pointing to the GxP ICSM instance on EU10.
- The core gap is intelligent guidance: knowing which fields are mandatory per study type — this requires LLM reasoning, not standard configuration.
- Three ICSM APIs are primary: Study Service (create/read studies), Program API (fetch programs), Config Service (reference/master data).
- The agent should support both create and read intents, making it a full study assistant, not just a wizard.

## Recommendations

### ICSM Study Creation AI Agent

#### Executive Summary

AI agent with ICSM REST integration for guided study creation and data retrieval

#### Recommended Solution

A pro-code Python AI agent (A2A protocol) that integrates directly with the SAP ICSM REST APIs via OAuth2 client credentials. The agent uses an LLM to interpret the user's study intent, determines which fields are mandatory based on study type/context, collects missing information conversationally, fetches master data (programs, configurations, existing studies) from ICSM, and creates the study via the Study Service API. The agent also handles read queries — users can ask for any study details and the agent retrieves them on demand.

#### Recommended solution category

AI Agent

#### Intent fit
92%
