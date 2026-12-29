from __future__ import annotations

import re
from typing import Any

from sqlalchemy import create_engine, text

FORBIDDEN = re.compile(
    r"\b(DROP|DELETE|TRUNCATE|UPDATE|INSERT|ALTER\s+TABLE\s+\S+\s+DROP|GRANT|REVOKE|COPY|EXECUTE|DO\s+\$\$)\b",
    re.IGNORECASE,
)
ALLOWED_START = re.compile(
    r"^\s*(CREATE\s+TABLE|CREATE\s+(UNIQUE\s+)?INDEX|ALTER\s+TABLE|COMMENT\s+ON)\b",
    re.IGNORECASE,
)


def split_sql(sql_text: str) -> list[str]:
    cleaned_lines = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("--"):
            continue
        cleaned_lines.append(line)
    statements = []
    for part in "\n".join(cleaned_lines).split(";"):
        stmt = part.strip()
        if stmt:
            statements.append(stmt)
    return statements


def validate_sql(sql_text: str) -> dict[str, Any]:
    statements = split_sql(sql_text)
    errors: list[str] = []
    if not statements:
        errors.append("No SQL statements found.")
    for stmt in statements:
        if FORBIDDEN.search(stmt):
            errors.append(f"Rejected potentially destructive or unapproved statement: {stmt[:80]}")
        elif not ALLOWED_START.search(stmt):
            errors.append(f"Statement type is not allowed for generated schema execution: {stmt[:80]}")
    return {
        "ok": not errors,
        "statement_count": len(statements),
        "errors": errors,
        "statements": statements,
    }


def execute_in_isolated_database(sql_text: str, database_url: str) -> dict[str, Any]:
    check = validate_sql(sql_text)
    if not check["ok"]:
        return {"executed": False, "ok": False, "errors": check["errors"], "results": []}

    engine = create_engine(database_url, pool_pre_ping=True)
    results = []
    try:
        with engine.begin() as conn:
            if database_url.startswith("sqlite"):
                conn.execute(text("PRAGMA foreign_keys=ON"))
            else:
                conn.execute(text("CREATE SCHEMA IF NOT EXISTS caremodel_generated"))
                conn.execute(text("SET search_path TO caremodel_generated"))
            for stmt in check["statements"]:
                conn.execute(text(stmt))
                results.append({"statement": stmt[:200], "ok": True})
            if not database_url.startswith("sqlite"):
                tables = conn.execute(
                    text(
                        "SELECT table_name FROM information_schema.tables "
                        "WHERE table_schema = 'caremodel_generated' ORDER BY table_name"
                    )
                ).fetchall()
            else:
                tables = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")).fetchall()
        return {
            "executed": True,
            "ok": True,
            "errors": [],
            "results": results,
            "tables": [row[0] for row in tables],
        }
    except Exception as exc:  # noqa: BLE001
        return {"executed": True, "ok": False, "errors": [str(exc)], "results": results}
    finally:
        engine.dispose()
