# ICSM API Discovery Results

## Primary APIs (in scope for this agent)

### 1. Clinical Study Service
- **Name**: Clinical Study
- **Type**: OData / REST
- **ORD ID**: `sap.icsm:apiResource:SAP_ICSM_StudyService:v1`
- **Live Base URL**: `[REDACTED] **Key Endpoints**:
  - `GET /Studies` — list all studies (supports `$filter`, `$top`, `$skip`, `$select`)
  - `GET /Studies('{StudyID}')` — get single study by ID
  - `POST /Studies` — create a new study
- **Auth**: OAuth2 Client Credentials
  - Token URL: `[REDACTED]  - Client ID: stored in env var `ICSM_CLIENT_ID`
  - Client Secret: stored in env var `ICSM_CLIENT_SECRET`
- **Spec file**: `clinical-study.json` (download expired — use live endpoint)

### 2. Clinical Program API
- **Name**: Clinical Program
- **Type**: OData
- **ORD ID**: `sap.icsm:apiResource:ProgramAPIV1:v1`
- **Key Endpoints**:
  - `GET /Programs` — list all clinical programs
  - `GET /Programs('{ProgramID}')` — get single program
- **Spec file**: `clinical-program.json` (download expired — use live endpoint)

### 3. Clinical Study Configuration Service
- **Name**: Clinical Study Configuration
- **Type**: OData
- **ORD ID**: `sap.icsm:apiResource:SAP_ICSM_ConfigService:v1`
- **Key Endpoints**:
  - `GET /StudyTypes` — list supported study types
  - `GET /TherapeuticAreas` — list therapeutic areas
  - `GET /Phases` — list clinical trial phases
  - `GET /Configurations` — list all configuration values
- **Spec file**: `clinical-study-config.json` (download expired — use live endpoint)

## Notes

- All three APIs share the same OAuth2 token endpoint and client credentials.
- No MCP servers exist for any of these APIs — MCP translation files must be generated via the `mcp-translation-file` skill from the EDMX/OpenAPI specs.
- API spec files could not be downloaded (pre-signed URLs expired). The `mcp-translation-file` skill should be invoked using the live API hub link: https://api.sap.com/api/SAP_ICSM_StudyService/overview
