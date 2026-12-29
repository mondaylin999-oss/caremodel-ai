# CareModel AI

**From Healthcare Data to Trusted Models.**

CareModel AI is a healthcare data engineering prototype. It uses a coordinated team of specialized agents, deterministic validation, and human approval to turn unstructured requirements and raw datasets into a documented relational model.

This application is **not** a medical diagnosis, treatment, or clinical decision system. It does **not** claim HIPAA, GDPR, Indian DPDP, HL7 FHIR, ICD, or SNOMED CT compliance.

## Problem statement

Healthcare providers often keep patients, doctors, appointments, billing, and services in disconnected spreadsheets and documents. Column names conflict, identifiers are missing, dates are inconsistent, and business rules contradict each other. Building a trustworthy database from those materials usually requires scarce data-engineering expertise.

## Proposed solution

CareModel AI provides a project workspace where a team can upload requirements and datasets, run a multi-agent workflow, inspect data-quality findings, review uncertain modeling decisions, and export SQL, an ER diagram, and an engineering report.

## Features

- Project workspace with multi-file upload and previews
- Deterministic dataset profiling and quality scoring
- Nine specialized agents with explicit inputs, outputs, and tool limits
- Evidence-based model, SQL, SQLAlchemy, Alembic, and ER diagram generation
- Isolated SQL execution and constraint tests
- Human review center with approve / reject / edit / clarify / resume
- Demo workspace for CareBridge Medical Center using synthetic data
- Clearly labeled demo mode when no live LLM key is configured

## Architecture

See [documentation/ARCHITECTURE.md](documentation/ARCHITECTURE.md).

Frontend: Next.js, React, TypeScript, Tailwind CSS.  
Backend: Python, FastAPI, Pydantic, SQLAlchemy, Alembic.  
Database: PostgreSQL primary, SQLite fallback.  
Agents: custom orchestrated state machine with structured outputs.

## Agent responsibilities

| Agent | Responsibility |
| --- | --- |
| Intake | Inventory files, extract text, classify documents |
| Requirement analyst | Extract requirements, entities, rules, contradictions |
| Dataset profiler | Compute quality statistics and referential issues |
| Terminology | Map similar healthcare field names without claiming standards compliance |
| Model architect | Generate entities, keys, SQL, and diagrams from evidence |
| Validation | Run deterministic schema and constraint checks |
| Correction | Propose revisions and enforce a retry limit |
| Human review | Escalate unresolved questions |
| Documentation | Produce a report that separates verified results from suggestions |

## AI workflow

INPUT → INTAKE → REQUIREMENT ANALYSIS → DATA PROFILING → TERMINOLOGY → MODEL GENERATION → VALIDATION → CORRECTION → HUMAN REVIEW → FINAL OUTPUT

The orchestrator stores execution history, retries crashed agents, stops for human review, and resumes after decisions.

## Database architecture

Platform metadata tables are separate from generated healthcare schemas. See [documentation/DATABASE_DESIGN.md](documentation/DATABASE_DESIGN.md).

## Folder structure

```
CAREMODEL_AI/
  frontend/
  backend/
  agents/
  database/
  migrations/
  tests/
  sample_data/
  sample_documents/
  documentation/
  docker-compose.yml
  .env.example
  README.md
```

## Prerequisites

- Python 3.12+
- Node.js 22+
- Optional: PostgreSQL 16 and Docker Compose

## Installation

```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cd frontend && npm install && cd ..
```

## Environment setup

Edit `.env`. Leave `LLM_PROVIDER=demo` to run without paid credentials.

To use a live OpenAI-compatible provider:

```
LLM_PROVIDER=openai
LLM_API_KEY=your-key
LLM_MODEL=gpt-4o-mini
LLM_BASE_URL=https://api.openai.com/v1
```

Files are processed locally in demo mode. A live provider receives extracted text only when explicitly configured.

## Run locally

PostgreSQL, if available:

```bash
# optional
createdb caremodel
```

If PostgreSQL is unreachable, the backend falls back to SQLite.

```bash
# terminal 1
source .venv/bin/activate
PYTHONPATH=backend:. python backend/run.py

# terminal 2
cd frontend
npm run dev
```

Open http://localhost:3000

## Docker

```bash
docker compose up --build
```

## Database migrations

```bash
PYTHONPATH=backend:. alembic upgrade head
```

The API also creates tables on startup for local demonstration.

## Demo credentials

- Email: `demo@caremodel.ai`
- Password: `CareModelDemo123!`

The seeded project is **CareBridge HIS Modernization**.

## Tests

```bash
source .venv/bin/activate
pytest -q
cd frontend && npm test && npm run typecheck && npm run lint && npm run build
```

## Run the demo

1. Sign in with the demo credentials.
2. Open the CareBridge project.
3. Start the workflow.
4. Inspect quality findings, the proposed model, and the ER diagram.
5. Resolve the three review questions.
6. Open validation, SQL, and reports after the workflow resumes.

A five-minute script is in [documentation/DEMO_SCRIPT.md](documentation/DEMO_SCRIPT.md).

## Limitations

See [documentation/KNOWN_LIMITATIONS.md](documentation/KNOWN_LIMITATIONS.md).

## Future improvements

- Optional standards mapping packs
- Richer lineage views
- Additional LLM providers
- Stronger governance workflows

## GitHub Pages demo

The docs/ folder is a static export of the CareModel AI frontend for GitHub Pages. It runs in the browser without the FastAPI backend.

docs/static-api.js replays responses captured from the FastAPI demo backend for the seeded CareBridge project. Sign in with the prefilled demo account (demo@caremodel.ai). You can open the dashboard, projects list, settings, and the CareBridge workspace pages: upload list, datasets, quality, requirements, workflow, model, ER diagram, SQL, validation, review, reports, and history. Resolving the three human-review questions is stored in this browser's localStorage. After all three are resolved, the demo switches to the captured completed state, so the generated report is shown. Reset demo clears those saved decisions.

These backend features do not work in the static demo:

- Uploading files returns an error. Only the seeded CareBridge files are shown.
- Editing the data model is not available.
- Other actions that would run the backend, including a real workflow run on new data, are not available. Starting the workflow returns the captured workflow status instead of running the agents.
- A project created in the browser is saved in localStorage and listed, but its detail pages were not exported, so opening that project returns a 404.
- Nothing is computed by FastAPI, a database, or an LLM. The pages show captured demo responses.

The export uses the base path /caremodel-ai, which matches https://mondaylin999-oss.github.io/caremodel-ai/. Serve the docs/ folder at that path, or open it through GitHub Pages for this repository. Set Pages to deploy from the main branch and the /docs folder.

The Next.js and FastAPI source at the repository root is unchanged and still runs locally as described above.
