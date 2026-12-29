# CareModel AI platform database

This directory documents the application metadata database.

- Platform tables live in the CareModel AI database (PostgreSQL primary, SQLite fallback).
- Generated healthcare schemas are stored as artifacts and executed only in an isolated validation database or schema.
- Organization isolation is enforced in the API by membership checks.

See `schema.sql` for a readable table inventory and `../migrations` for Alembic revisions.
