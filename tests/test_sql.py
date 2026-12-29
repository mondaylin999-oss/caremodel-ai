from pathlib import Path

from agents.model_architect import ModelArchitectAgent
from app.services.sql_safety import execute_in_isolated_database, validate_sql


def test_sql_generation_and_safety():
    result = ModelArchitectAgent().run(
        {
            "requirements": {"entities": ["Patient", "Doctor", "Department", "Appointment", "Service", "Invoice", "Payment"]},
            "profiling": {"profiles": []},
            "human_decisions": {"doctor_appointment_link": "resolve_to_doctor_id"},
        }
    )
    sql = result.output["sql"]
    assert "CREATE TABLE patients" in sql
    assert "FOREIGN KEY" in sql
    assert "CHECK (payment_amount >= 0)" in sql
    check = validate_sql(sql)
    assert check["ok"], check["errors"]
    rejected = validate_sql("DROP TABLE patients;")
    assert rejected["ok"] is False


def test_sql_executes_in_isolated_sqlite(tmp_path: Path):
    result = ModelArchitectAgent().run(
        {
            "requirements": {"entities": ["Patient", "Doctor", "Department"]},
            "profiling": {"profiles": []},
            "human_decisions": {},
        }
    )
    db_url = f"sqlite:///{tmp_path / 'iso.db'}"
    execution = execute_in_isolated_database(result.output["sql"], db_url)
    assert execution["ok"], execution
    assert "patients" in execution["tables"]
