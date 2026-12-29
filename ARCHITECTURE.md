# Architecture

CareModel AI is a modular full-stack prototype.

## Runtime

- Next.js frontend on port 3000
- FastAPI backend on port 8000
- PostgreSQL for platform metadata, with SQLite fallback
- Local filesystem for uploaded files

## Layers

1. **UI** — project workspace, workflow board, review center, ER viewer
2. **API** — authenticated REST endpoints with organization isolation
3. **Services** — ingestion, profiling, SQL safety, audit logging
4. **Agents** — nine role-limited agents coordinated by an orchestrator
5. **Persistence** — SQLAlchemy models and Alembic migrations

## Data separation

Platform tables store users, projects, agent runs, and review decisions. Generated healthcare schemas are stored as artifacts and executed only in an isolated validation database.

## Demo mode

If no live LLM key is configured, agents use deterministic extractors and label their outputs as demo responses. Quality scores and validation results remain computed.
