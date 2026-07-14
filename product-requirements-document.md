# Product Requirements Document (PRD)

**Title:** ICSM Study Creation AI Agent
**Date:** 2026-07-10
**Owner:** Clinical Supply Planning Team
**Solution Category:** AI Agent

---

## Product Purpose & Value Proposition

**Elevator Pitch:**
Clinical supply planners waste significant time navigating complex ICSM forms, manually looking up master data, and figuring out which fields are mandatory for each study type. This AI agent acts as a knowledgeable assistant — it understands the study context, fetches master data automatically, asks only for what is missing, and creates the study in SAP ICSM on behalf of the user.

**Business Need:**
Creating a clinical study in SAP Intelligent Clinical Supply Management (ICSM) for Planning requires domain knowledge, familiarity with mandatory fields per study type, and manual cross-referencing of existing programs and configurations. This friction slows down clinical supply planning and introduces risk of incomplete or incorrect study setup.

**Expected Value:**
- Reduced time to create a new clinical study — from form navigation to a completed record
- Fewer errors caused by missing mandatory fields or incorrect master data references
- Planners can query existing study data conversationally without navigating the ICSM UI

**Product Objectives (Prioritized):**
1. Enable guided, conversational study creation in ICSM with intelligent mandatory field collection
2. Automatically fetch and present relevant master data (programs, configurations, existing studies) before prompting the user
3. Allow users to query any study or related ICSM data through natural language on demand

---

## User Profiles & Personas

### Primary Persona: Priya — Clinical Supply Planner

Priya is a 36-year-old clinical supply planner at a global pharmaceutical company. She is responsible for setting up and maintaining studies in SAP ICSM for Planning across multiple Phase II and Phase III trials. She interacts with ICSM daily but finds the study creation process tedious — each study type has different mandatory fields, and she frequently has to look up existing programs and configurations before she can fill in the form. She is comfortable using chat-based tools and would benefit from an assistant that knows what to ask and can pull data from the system without her switching screens. Her success measure is: a correctly configured study created quickly, with no missing required fields.

### Secondary Persona: Marco — Clinical Supply Manager

Marco manages a team of planners. He occasionally needs to retrieve study details or check the status of a study without navigating deep into ICSM. He wants to ask questions like "What studies do we have linked to Program XYZ?" and get an immediate answer.

---

## User Goals & Tasks

### For Priya (Clinical Supply Planner):

**Goals:**
- Create a new clinical study in ICSM correctly and quickly, without memorising which fields are mandatory per study type
- Avoid switching between ICSM screens to look up programs or configurations

**Key Tasks:**
- Describe the study intent in natural language to the agent
- Confirm or correct master data suggestions fetched by the agent
- Provide only the data the agent cannot retrieve automatically
- Review the created study confirmation returned by the agent

### For Marco (Clinical Supply Manager):

**Goals:**
- Retrieve study or program information from ICSM without navigating the UI

**Key Tasks:**
- Ask natural language questions about existing studies, programs, or configurations
- Receive structured, accurate answers sourced directly from ICSM

---

## Product Principles

1. **Ask only what is needed**: The agent should never ask for data it can fetch from ICSM itself.
2. **Context-aware guidance**: The mandatory fields presented to the user must reflect the specific study type and context, not a generic list.
3. **Transparent actions**: Before creating a study, the agent confirms the full set of collected data with the user.
4. **Read and write parity**: The agent must be equally capable at answering queries about existing data as it is at creating new records.

---

## Goals and Non-Goals

### Goals (In Scope)

- Guided conversational study creation in SAP ICSM for Planning via the ICSM Study Service API
- Automatic retrieval of master data: programs (Program API), configurations (Config Service), and existing studies (Study Service)
- Context-aware identification of mandatory fields per study type using LLM reasoning
- Natural language query handling for any study or related ICSM data
- OAuth2 authentication against the GxP ICSM instance on EU10

### Non-Goals (Out of Scope)

- Demand planning or supply forecasting (future extension via SAP IBP integration)
- Modifying or deleting existing studies
- Building a standalone UI — the agent is accessed via the existing agent chat interface
- Integration with Clinical Trial Management Systems (CTMS) in this version

---

## Requirements

### Must-Have Requirements

**R1: Conversational Study Creation**

- **Problem to Solve**: Planners must navigate complex ICSM forms and recall mandatory fields per study type, which is error-prone and time-consuming.
- **User Story**: As a clinical supply planner, I need the agent to guide me through study creation by asking only for the fields I must provide, so that I can create a correctly configured study without deep ICSM knowledge.
- **Acceptance Criteria**:
  - Given a user describes a study intent, when the agent processes it, then it fetches relevant master data and identifies mandatory fields for that study type before prompting the user.
  - Given all required data is collected, when the user confirms, then the agent submits the study creation request to the ICSM Study Service API.
  - Given a successful API response, when the study is created, then the agent returns a confirmation with the new study ID.
- **Maps to Objective**: Objective 1
- **Priority Rank**: 1

**R2: Automatic Master Data Retrieval**

- **Problem to Solve**: Planners manually look up programs, configurations, and existing studies before filling in a form, which wastes time and risks inconsistency.
- **User Story**: As a clinical supply planner, I need the agent to automatically retrieve relevant programs, configurations, and study references from ICSM, so that I do not have to switch screens or look up reference data manually.
- **Acceptance Criteria**:
  - Given a study creation intent, when the agent starts the guided flow, then it calls the Program API and Config Service to retrieve and present relevant options before asking the user for input.
  - Given a retrieved list of programs or configurations, when presented to the user, then the user can select from the fetched values or provide a different one.
- **Maps to Objective**: Objective 2
- **Priority Rank**: 2

**R3: Natural Language Study Query**

- **Problem to Solve**: Managers and planners need to retrieve study details from ICSM without navigating the application UI.
- **User Story**: As a clinical supply manager, I need to ask the agent questions about existing studies in natural language, so that I can get accurate answers without opening ICSM.
- **Acceptance Criteria**:
  - Given a user asks a question about a study (e.g., "Show me all studies linked to Program X"), when the agent processes it, then it queries the ICSM Study Service API and returns a structured, readable response.
  - Given a query returns no results, when the agent processes it, then it clearly informs the user that no matching records were found.
- **Maps to Objective**: Objective 3
- **Priority Rank**: 3

**R4: Study Creation Confirmation Step**

- **Problem to Solve**: Users need to verify all collected data before the agent submits the study to ICSM, to prevent incorrect records from being created.
- **User Story**: As a clinical supply planner, I need to review and confirm all study data before the agent submits it, so that I remain in control of what gets created in the system.
- **Acceptance Criteria**:
  - Given all mandatory fields have been collected, when the agent is ready to create the study, then it presents a summary of all fields and waits for explicit user confirmation before calling the API.
  - Given the user requests a change at the confirmation step, when the agent receives the correction, then it updates the relevant field and re-presents the summary.
- **Maps to Objective**: Objectives 1 and 2
- **Priority Rank**: 4

---

### High-Want Requirements

**R5: Error Handling and API Failure Communication**

- **Problem to Solve**: If the ICSM API returns an error, the user must be informed clearly and given actionable guidance.
- **User Story**: As a clinical supply planner, I need the agent to clearly explain what went wrong when the study creation fails, so that I can take corrective action.
- **Priority Rank**: 1

**R6: Session Context Retention**

- **Problem to Solve**: Within a session, users may ask follow-up questions or continue a partially completed study creation — the agent should retain context.
- **User Story**: As a clinical supply planner, I need the agent to remember what I told it earlier in the conversation, so that I do not have to repeat myself.
- **Priority Rank**: 2

---

## Non-Functional Requirements

### Performance
- **Latency**: API calls to ICSM should complete within 5 seconds under normal load; the agent should respond within 10 seconds end-to-end.

### Reliability
- **Availability**: Dependent on ICSM system availability; the agent must handle ICSM downtime gracefully with a user-facing message.
- **Fallback**: If master data retrieval fails, the agent must still allow the user to proceed by entering values manually.

### Explainability
- **Traceability**: Each action taken by the agent (fetch, create, confirm) is logged with timestamp, action type, and outcome.
- **Decision Logging**: Mandatory field determination per study type is logged to enable debugging and audit.
- **Uncertainty Communication**: If the agent cannot determine mandatory fields for an unusual study type, it informs the user and requests manual input.

---

## Solution Architecture

**Architecture Overview:**
A pro-code Python AI agent deployed on SAP BTP, communicating via the A2A protocol. It authenticates to the ICSM GxP instance on EU10 using OAuth2 client credentials, then calls three ICSM REST APIs: Study Service (create/read studies), Program API (fetch programs), and Configuration Service (fetch reference data). An LLM is used to interpret user intent, determine mandatory fields, and drive the conversational flow.

**Key Components:**

- **ICSM Study Agent**: Core Python agent — handles intent classification, conversation management, mandatory field reasoning, and API orchestration.
- **ICSM Study Service** (`/api/study/v1/Studies`): Primary API for study creation and retrieval.
- **ICSM Program API**: Used to fetch existing clinical programs as reference data.
- **ICSM Configuration Service**: Used to retrieve configuration values and dropdowns for study setup.
- **OAuth2 Token Handler**: Fetches and caches access tokens from the ICSM token endpoint.
- **LLM (SAP AI Core)**: Interprets user intent and determines context-aware mandatory fields per study type.

**Integration Points:**

- ICSM Study Service: `[REDACTED] — read/write, per-user-request
- OAuth2 Token URL: `[REDACTED] — authentication, token cached per session

---

### Agent Extensibility & Instrumentation

**Agent Extensibility:**
- The mandatory field rule set must be externalised as a configurable data structure so new study types can be added without modifying core agent logic.
- The agent must expose a tool registration extension point so additional ICSM APIs (e.g., Inventory, Demand) can be added as new tools in future versions.
- Authentication configuration (token URL, client ID, secret) must be externalised as environment variables — not hardcoded.

**Business Step Instrumentation:**
All milestones must emit structured log statements for production observability. Log format: `[MILESTONE_ID].[achieved|missed]: [description]`

---

### Automation & Agent Behaviour

**Automation Level:** Hybrid — LLM-driven conversation with explicit user confirmation before write actions

**Actions the system performs without human approval:**
- Fetching master data (programs, configurations, existing studies) from ICSM
- Classifying user intent (create vs. query)
- Determining mandatory fields based on study type

**Actions that require human review or approval:**
- Creating a study in ICSM — always requires explicit user confirmation of the full data summary

**Model or engine used:** LLM via SAP AI Core (Generative AI Hub)

**Knowledge & data sources accessed:**
- ICSM Study Service: live study records and creation endpoint
- ICSM Program API: existing clinical programs
- ICSM Configuration Service: reference data and dropdown values

**Tools or connectors invoked:**
- `fetch_programs`: calls Program API — read-only
- `fetch_configurations`: calls Config Service — read-only
- `fetch_studies`: calls Study Service GET — read-only
- `create_study`: calls Study Service POST — write, requires user confirmation

**Guardrails & fail-safes:**
- The agent must never call `create_study` without an explicit user confirmation in the same session turn.
- If mandatory field determination fails (unknown study type), the agent falls back to presenting the full standard field list and prompting the user to fill in all fields.
- API errors from ICSM must be surfaced to the user in plain language — never silently swallowed.
- OAuth2 tokens are cached per session and refreshed on expiry — credentials are never logged.

---

## Milestones

### M1: User Intent Captured

- **Description**: The user has described the study they want to create or the query they want answered.
- **Achieved when**: The agent successfully classifies the user's input as either a study creation intent or a data query intent.
- **Log on achievement**: `M1.achieved: user intent captured — classified as [create|query]`
- **Log on miss**: `M1.missed: intent classification failed — user input was empty or unrecognisable`

### M2: Master Data Fetched

- **Description**: The agent has retrieved relevant programs, configurations, and related studies from ICSM.
- **Achieved when**: At least one successful API response is received from Program API or Config Service.
- **Log on achievement**: `M2.achieved: master data fetched — [N] programs, [N] config values retrieved`
- **Log on miss**: `M2.missed: master data retrieval failed — proceeding with manual input fallback`

### M3: Mandatory Data Collected

- **Description**: The agent has identified all mandatory fields for the given study type and collected values for each from the user.
- **Achieved when**: All required fields have a confirmed value (either fetched from ICSM or provided by the user).
- **Log on achievement**: `M3.achieved: all mandatory fields collected for study type [type]`
- **Log on miss**: `M3.missed: mandatory field collection incomplete — user did not provide required data`

### M4: Study Created

- **Description**: The agent has submitted the study creation request to the ICSM Study Service API and received a success response.
- **Achieved when**: The ICSM API returns a 201 response with a new study ID.
- **Log on achievement**: `M4.achieved: study created successfully — study ID [id]`
- **Log on miss**: `M4.missed: study creation failed — API returned [status_code]: [error_message]`

### M5: Study Details Retrieved

- **Description**: The agent has answered a user query about existing study or program data from ICSM.
- **Achieved when**: The agent returns a structured response to a data query with results sourced from the ICSM API.
- **Log on achievement**: `M5.achieved: query answered — [N] records returned for [query_summary]`
- **Log on miss**: `M5.missed: query returned no results or API call failed for [query_summary]`

---

## Risks, Assumptions, and Dependencies

### Risks

- **API schema gaps**: The ICSM Study Service API may not expose all fields required for certain study types — the agent must handle partial creation gracefully.
- **LLM reasoning accuracy**: The LLM may misclassify study types or miss mandatory fields for edge cases. The confirmation step is the primary safeguard.
- **Token expiry during long sessions**: OAuth2 tokens must be refreshed proactively to avoid mid-session failures.

### Assumptions

- The ICSM Study Service API at the provided URL supports both GET (list/read) and POST (create) operations for studies.
- The OAuth2 client credentials provided have sufficient permissions to read master data and create studies.
- The LLM available via SAP AI Core has sufficient context window to handle a multi-turn study creation conversation.

### Dependencies

- SAP Intelligent Clinical Supply Management for Planning (GxP instance, EU10)
- SAP AI Core (Generative AI Hub) for LLM access
- SAP BTP runtime for agent deployment
