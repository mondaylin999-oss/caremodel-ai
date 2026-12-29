# API documentation

Interactive OpenAPI docs are available at `http://localhost:8000/docs`.

## Authentication

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`

## Projects

- `GET /api/projects`
- `POST /api/projects`
- `GET /api/projects/{id}`
- `PATCH /api/projects/{id}`
- `DELETE /api/projects/{id}`

## Files and datasets

- `POST /api/projects/{id}/files`
- `GET /api/projects/{id}/files`
- `GET /api/files/{id}`
- `GET /api/projects/{id}/datasets`
- `GET /api/datasets/{id}/preview`
- `POST /api/datasets/{id}/profile`

## Workflow and models

- `POST /api/projects/{id}/workflow/start`
- `GET /api/projects/{id}/workflow`
- `GET /api/workflows/{id}/agents`
- `GET /api/agents/{id}/output`
- `GET /api/projects/{id}/models`
- `GET /api/models/{id}`
- `PATCH /api/models/{id}`
- `POST /api/models/{id}/validate`
- `GET /api/models/{id}/validation`

## Review and export

- `GET /api/projects/{id}/reviews`
- `POST /api/reviews/{id}/decision`
- `GET /api/models/{id}/export/sql`
- `GET /api/models/{id}/export/json`
- `GET /api/models/{id}/export/diagram`
- `GET /api/projects/{id}/report`

All endpoints except register, login, and health require a bearer token.
