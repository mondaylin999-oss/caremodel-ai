# Database design

## Platform tables

users, organizations, organization_members, projects, project_files, datasets, dataset_columns, dataset_quality_issues, requirements, identified_entities, identified_relationships, data_models, model_entities, model_attributes, model_relationships, generated_schemas, agent_runs, agent_messages, workflow_executions, validation_runs, validation_issues, human_review_requests, human_review_decisions, generated_reports, audit_logs.

## Isolation

Every project belongs to an organization. API handlers resolve the current user, load memberships, and return 404 when a project is outside that membership set.

## Generated schemas

The architect emits PostgreSQL DDL for healthcare tables such as patients, doctors, departments, appointments, services, invoices, invoice items, and payments. Those tables are created only in an isolated validation database during checks.

## Fallback

If `DATABASE_URL` is missing or PostgreSQL cannot be reached, the backend uses SQLite.
