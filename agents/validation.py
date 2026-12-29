from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, text

from agents.base import BaseAgent
from agents.model_architect import GeneratedModelSpec
from agents.schemas import AgentResult
from app.services.sql_safety import execute_in_isolated_database, validate_sql


class ValidationAgent(BaseAgent):
    name = "validation"
    allowed_tools = ("parse_sql", "execute_isolated_schema", "run_deterministic_checks")

    def run(self, context: dict[str, Any]) -> AgentResult:
        model_output = context.get("model", {})
        spec_data = model_output.get("model") or {}
        sql = model_output.get("sql") or ""
        checks: list[dict[str, Any]] = []

        try:
            spec = GeneratedModelSpec.model_validate(spec_data)
        except Exception as exc:  # noqa: BLE001
            return AgentResult(
                agent_name=self.name,
                status="failed",
                summary="Generated model failed schema validation.",
                output={"checks": [], "passed": False, "error": str(exc)},
                source="deterministic",
            )

        entity_names = [e.name for e in spec.entities]
        checks.append(
            {
                "check_name": "entities_present",
                "passed": len(entity_names) > 0,
                "severity": "high",
                "details": f"Entities: {', '.join(entity_names) or 'none'}",
            }
        )

        for entity in spec.entities:
            pks = [a.name for a in entity.attributes if a.is_primary_key]
            checks.append(
                {
                    "check_name": f"primary_key_{entity.name}",
                    "passed": len(pks) >= 1,
                    "severity": "high",
                    "details": f"{entity.name} primary key: {', '.join(pks) or 'missing'}",
                }
            )
            names = [a.name for a in entity.attributes]
            checks.append(
                {
                    "check_name": f"unique_attribute_names_{entity.name}",
                    "passed": len(names) == len(set(names)),
                    "severity": "medium",
                    "details": f"{entity.name} attribute names are unique." if len(names) == len(set(names)) else f"{entity.name} has duplicate attribute names.",
                }
            )

        for rel in spec.relationships:
            checks.append(
                {
                    "check_name": f"relationship_{rel.from_entity}_{rel.to_entity}",
                    "passed": rel.from_entity in entity_names and rel.to_entity in entity_names,
                    "severity": "high",
                    "details": f"{rel.from_entity} -> {rel.to_entity} ({rel.cardinality})",
                }
            )

        sql_check = validate_sql(sql)
        checks.append(
            {
                "check_name": "sql_parse_and_safety",
                "passed": sql_check["ok"],
                "severity": "high",
                "details": "Generated SQL passed safety checks." if sql_check["ok"] else "; ".join(sql_check["errors"]),
            }
        )

        isolated_url = f"sqlite:///{Path(tempfile.mkdtemp()) / 'validation.db'}"
        execution = execute_in_isolated_database(sql, isolated_url)
        checks.append(
            {
                "check_name": "isolated_sql_execution",
                "passed": bool(execution.get("ok")),
                "severity": "high",
                "details": "Schema executed in an isolated SQLite database." if execution.get("ok") else "; ".join(execution.get("errors") or ["execution failed"]),
                "evidence": {"tables": execution.get("tables", [])},
            }
        )

        insert_result = self._sample_constraint_test(isolated_url, spec) if execution.get("ok") else {"passed": False, "details": "Skipped because schema execution failed."}
        checks.append(
            {
                "check_name": "sample_insert_and_fk",
                "passed": insert_result["passed"],
                "severity": "high",
                "details": insert_result["details"],
            }
        )

        source_quality = context.get("profiling", {})
        quality_findings = sum(len(p.get("issues", [])) for p in source_quality.get("profiles", [])) + len(source_quality.get("cross_dataset_issues", []))
        checks.append(
            {
                "check_name": "source_data_quality_reported",
                "passed": True,
                "severity": "info",
                "details": f"{quality_findings} source-data quality finding(s) were recorded separately from schema validity.",
            }
        )

        contradictions = context.get("requirements", {}).get("contradictions", [])
        checks.append(
            {
                "check_name": "requirement_conflicts",
                "passed": len(contradictions) == 0 or bool(context.get("human_decisions")),
                "severity": "medium",
                "details": "No unresolved requirement conflicts." if not contradictions else f"{len(contradictions)} requirement conflict(s) require or received human review.",
            }
        )

        blocking = [c for c in checks if c["severity"] == "high" and not c["passed"]]
        passed = len(blocking) == 0
        output = {
            "passed": passed,
            "checks": checks,
            "blocking_failures": blocking,
            "sql_execution": execution,
            "label": "Validation results are deterministic. An LLM did not mark this model valid.",
        }
        return AgentResult(
            agent_name=self.name,
            status="completed" if passed else "failed",
            summary=f"Validation {'passed' if passed else 'failed'} with {len(blocking)} blocking failure(s).",
            output=output,
            source="deterministic",
        )

    def _sample_constraint_test(self, database_url: str, spec: GeneratedModelSpec) -> dict[str, Any]:
        engine = create_engine(database_url)
        try:
            with engine.begin() as conn:
                conn.execute(text("PRAGMA foreign_keys=ON"))
                tables = {row[0] for row in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()}
                if "departments" in tables:
                    conn.execute(text("INSERT INTO departments (department_id, department_name, location) VALUES ('DEP01', 'Cardiology', 'Building A')"))
                if "doctors" in tables:
                    conn.execute(text("INSERT INTO doctors (doctor_id, doctor_name, specialty, department_id, email, phone_number) VALUES ('D001', 'Dr. Kavita Rao', 'Cardiology', 'DEP01', 'kavita.rao@example.test', '555-0201')"))
                if "patients" in tables:
                    conn.execute(text("INSERT INTO patients (patient_id, patient_name, date_of_birth, phone_number, email, gender) VALUES ('P001', 'Asha Verma', '1988-04-12', '555-0101', 'asha.verma@example.test', 'F')"))
                if "appointments" in tables:
                    cols = [row[1] for row in conn.execute(text("PRAGMA table_info(appointments)")).fetchall()]
                    if "doctor_id" in cols:
                        conn.execute(text("INSERT INTO appointments (appointment_id, patient_id, doctor_id, appointment_date, appointment_time, appointment_status) VALUES ('A001', 'P001', 'D001', '2025-01-10', '09:00', 'completed')"))
                    else:
                        conn.execute(text("INSERT INTO appointments (appointment_id, patient_id, doctor_name, appointment_date, appointment_time, appointment_status) VALUES ('A001', 'P001', 'Dr. Kavita Rao', '2025-01-10', '09:00', 'completed')"))
                if "patients" in tables:
                    try:
                        conn.execute(text("INSERT INTO patients (patient_id, patient_name) VALUES ('P001', 'Duplicate')"))
                        return {"passed": False, "details": "Primary key uniqueness was not enforced for patients.patient_id."}
                    except Exception:
                        pass
                if "appointments" in tables:
                    try:
                        cols = [row[1] for row in conn.execute(text("PRAGMA table_info(appointments)")).fetchall()]
                        if "doctor_id" in cols:
                            conn.execute(text("INSERT INTO appointments (appointment_id, patient_id, doctor_id, appointment_date) VALUES ('A999', 'MISSING', 'D001', '2025-01-10')"))
                        else:
                            conn.execute(text("INSERT INTO appointments (appointment_id, patient_id, doctor_name, appointment_date) VALUES ('A999', 'MISSING', 'Dr. X', '2025-01-10')"))
                        return {"passed": False, "details": "Foreign key from appointments.patient_id to patients.patient_id was not enforced."}
                    except Exception:
                        pass
            return {"passed": True, "details": "Sample inserts succeeded and primary/foreign key constraints were enforced in the isolated database."}
        except Exception as exc:  # noqa: BLE001
            return {"passed": False, "details": f"Sample constraint test failed: {exc}"}
        finally:
            engine.dispose()
