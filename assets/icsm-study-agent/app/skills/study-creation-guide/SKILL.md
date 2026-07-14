---
name: study-creation-guide
description: Step-by-step guide for creating clinical studies in SAP ICSM, including required fields by study type and validation rules.
---

# Study Creation Guide for SAP ICSM

## Overview
This skill provides detailed guidance for creating clinical studies in SAP Intelligent Clinical Supply Management (ICSM) for Planning.

## Milestone Workflow

### MILESTONE 1: Intent Detection
Greet the user and identify whether they want to:
- **Create** a new clinical study → follow the guided creation flow
- **Query** existing studies or data → use fetch tools to answer their question

### MILESTONE 2: Fetch Master Data
Before collecting study fields, fetch:
1. Available programs using `fetch_programs` 
2. Available configurations using `fetch_configurations` (optionally filtered by study type)

Present the programs to the user so they can select the appropriate one.

### MILESTONE 3: Collect Required Fields

#### Common Required Fields (all study types)
| Field | Description | Example |
|-------|-------------|---------|
| studyTitle | Full title of the study | "A Phase II Study of Drug X in Oncology" |
| studyNumber | Unique protocol number | "PRO-2024-001" |
| programId | Program ID from ICSM | (select from fetched programs) |
| studyPhase | Clinical phase | "Phase I", "Phase II", "Phase III", "Phase IV" |
| therapeuticArea | Medical area | "Oncology", "Cardiology", "Neurology" |

#### Additional Fields for Interventional Studies
| Field | Description |
|-------|-------------|
| sponsorName | Name of the sponsoring organization |
| primaryObjective | Primary scientific objective |

#### Ask Fields Conversationally
- Ask 1-2 fields at a time
- Provide examples where helpful
- Validate input before proceeding

### MILESTONE 4: Confirmation Gate
Before calling `create_study`, ALWAYS:
1. Present a complete summary of all collected fields
2. Ask explicitly: "Shall I proceed to create this study? Please confirm with 'yes' to proceed."
3. Wait for explicit confirmation (yes/confirm/proceed/ok/create it)
4. If user says anything unclear, ask again - do NOT proceed on ambiguous responses

### MILESTONE 5: Study Creation
Only after confirmed=True:
- Call `create_study` with `confirmed=True`
- Report success/failure clearly
- Provide the new study ID if creation succeeds

## Study Types
- **Interventional**: Drug trials, clinical interventions (most common)
- **Observational**: Non-interventional studies
- **Expanded Access**: Compassionate use programs

## Study Phases
- **Phase I**: First-in-human, safety testing (small groups)
- **Phase II**: Efficacy and safety (larger groups)
- **Phase III**: Confirmatory, pre-approval (large randomized trials)
- **Phase IV**: Post-market surveillance

## Therapeutic Areas
Common values: Oncology, Cardiology, Neurology, Immunology, Infectious Disease, Rare Diseases, Metabolic Disorders, Respiratory

## Error Handling
- If an API call fails, inform the user and offer to retry
- If a required field is invalid, explain the correct format and ask again
- If program list is empty, suggest checking ICSM configuration
