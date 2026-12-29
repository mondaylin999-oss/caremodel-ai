from pathlib import Path

import pandas as pd

from app.services.profiling import detect_referential_issues, profile_dataframe

ROOT = Path(__file__).resolve().parents[1]


def test_duplicate_and_missing_detection():
    df = pd.read_csv(ROOT / "sample_data" / "patients.csv")
    profile = profile_dataframe(df, "patients.csv")
    types = {issue["issue_type"] for issue in profile["issues"]}
    assert "duplicate_rows" in types or "duplicate_ids" in types
    assert "missing_values" in types
    assert "invalid_dates" in types
    assert profile["quality_score"] < 100
    assert "patient_id" in [c["name"] for c in profile["columns"]]


def test_billing_invalid_amounts():
    df = pd.read_csv(ROOT / "sample_data" / "billing.csv")
    profile = profile_dataframe(df, "billing.csv")
    types = {issue["issue_type"] for issue in profile["issues"]}
    assert "invalid_amount" in types or "invalid_numeric" in types


def test_referential_and_department_issues():
    frames = {
        "patients.csv": pd.read_csv(ROOT / "sample_data" / "patients.csv"),
        "doctors.csv": pd.read_csv(ROOT / "sample_data" / "doctors.csv"),
        "appointments.csv": pd.read_csv(ROOT / "sample_data" / "appointments.csv"),
        "billing.csv": pd.read_csv(ROOT / "sample_data" / "billing.csv"),
        "departments.csv": pd.read_csv(ROOT / "sample_data" / "departments.csv"),
    }
    issues = detect_referential_issues(frames)
    types = {issue["issue_type"] for issue in issues}
    assert "orphaned_foreign_key" in types
    assert "missing_foreign_key" in types
    assert "inconsistent_department_names" in types
