from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from typing import Any

import pandas as pd

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[0-9+\-().\s]{7,20}$")
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%Y/%m/%d")


def _is_blank(value: Any) -> bool:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return True
    if pd.isna(value):
        return True
    return str(value).strip() == ""


def _detect_date_formats(series: pd.Series) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for value in series.dropna().astype(str):
        text = value.strip()
        if not text:
            continue
        matched = False
        for fmt in DATE_FORMATS:
            try:
                datetime.strptime(text, fmt)
                counts[fmt] += 1
                matched = True
                break
            except ValueError:
                continue
        if not matched:
            counts["unparsed"] += 1
    return dict(counts)


def _looks_like_date_column(name: str, series: pd.Series) -> bool:
    lowered = name.lower()
    if any(token in lowered for token in ("date", "dob", "birth")):
        return True
    sample = [str(v) for v in series.dropna().head(12)]
    hits = 0
    for value in sample:
        for fmt in DATE_FORMATS:
            try:
                datetime.strptime(value.strip(), fmt)
                hits += 1
                break
            except ValueError:
                continue
    return hits >= max(2, len(sample) // 2) if sample else False


def infer_type(series: pd.Series) -> str:
    non_null = series.dropna()
    if non_null.empty:
        return "string"
    numeric = pd.to_numeric(non_null, errors="coerce")
    if numeric.notna().mean() >= 0.9:
        if (numeric.dropna() % 1 == 0).all():
            return "integer"
        return "number"
    if _looks_like_date_column(str(series.name), series):
        return "date"
    return "string"


def profile_dataframe(df: pd.DataFrame, dataset_name: str) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    columns_out: list[dict[str, Any]] = []
    row_count = int(len(df))
    col_count = int(len(df.columns))

    duplicate_rows = int(df.duplicated().sum())
    if duplicate_rows:
        issues.append(
            {
                "issue_type": "duplicate_rows",
                "severity": "high",
                "column_name": None,
                "description": f"{duplicate_rows} duplicate row(s) detected in {dataset_name}.",
                "row_refs": [int(i) for i in df.index[df.duplicated()].tolist()[:20]],
                "suggested_correction": "Review duplicate rows and keep a single canonical record after human approval.",
            }
        )

    missing_cells = 0
    invalid_cells = 0

    for column in df.columns:
        series = df[column]
        name = str(column)
        blanks = series.map(_is_blank)
        null_count = int(blanks.sum())
        missing_cells += null_count
        unique_count = int(series.dropna().astype(str).str.strip().replace("", pd.NA).dropna().nunique())
        inferred = infer_type(series)
        samples = [str(v) for v in series.dropna().astype(str).head(5).tolist()]
        stats: dict[str, Any] = {"blank_count": null_count}

        if null_count:
            issues.append(
                {
                    "issue_type": "missing_values",
                    "severity": "medium" if null_count < row_count else "high",
                    "column_name": name,
                    "description": f"{null_count} missing or empty value(s) in {dataset_name}.{name}.",
                    "row_refs": [int(i) for i in df.index[blanks].tolist()[:20]],
                    "suggested_correction": "Collect missing values or mark the field optional after review.",
                }
            )

        id_like = name.lower().endswith("_id") or name.lower() in {"id", "invoice_id", "appointment_id", "patient_id"}
        dataset_key = dataset_name.lower().replace(".csv", "").replace(".xlsx", "").replace(".json", "")
        likely_pk = name.lower() in {
            "id",
            f"{dataset_key[:-1]}_id" if dataset_key.endswith("s") else f"{dataset_key}_id",
            "patient_id" if "patient" in dataset_key else "",
            "doctor_id" if "doctor" in dataset_key else "",
            "appointment_id" if "appoint" in dataset_key else "",
            "invoice_id" if "bill" in dataset_key or "invoice" in dataset_key else "",
            "department_id" if "depart" in dataset_key else "",
            "service_code" if "service" in dataset_key else "",
        }
        if likely_pk and unique_count < (row_count - null_count) and unique_count > 0:
            dup_ids = series.astype(str).str.strip()
            duplicated_mask = dup_ids.duplicated(keep=False) & ~blanks
            issues.append(
                {
                    "issue_type": "duplicate_ids",
                    "severity": "high",
                    "column_name": name,
                    "description": f"{name} is not unique in {dataset_name} ({unique_count} distinct values across {row_count} rows).",
                    "row_refs": [int(i) for i in df.index[duplicated_mask].tolist()[:20]],
                    "suggested_correction": "Investigate duplicate identifiers before using the column as a primary key.",
                }
            )

        if inferred == "date" or _looks_like_date_column(name, series):
            formats = _detect_date_formats(series)
            stats["date_formats"] = formats
            invalid_idx = []
            for idx, value in series.items():
                if _is_blank(value):
                    continue
                text = str(value).strip()
                parsed = False
                for fmt in DATE_FORMATS:
                    try:
                        datetime.strptime(text, fmt)
                        parsed = True
                        break
                    except ValueError:
                        continue
                if not parsed:
                    invalid_idx.append(int(idx))
            if invalid_idx:
                invalid_cells += len(invalid_idx)
                issues.append(
                    {
                        "issue_type": "invalid_dates",
                        "severity": "high",
                        "column_name": name,
                        "description": f"{len(invalid_idx)} invalid date value(s) in {dataset_name}.{name}.",
                        "row_refs": invalid_idx[:20],
                        "suggested_correction": "Standardize dates to ISO-8601 (YYYY-MM-DD) after review.",
                    }
                )
            parsed_formats = [k for k in formats if k != "unparsed"]
            if len(parsed_formats) > 1:
                issues.append(
                    {
                        "issue_type": "inconsistent_date_formats",
                        "severity": "medium",
                        "column_name": name,
                        "description": f"Multiple date formats found in {dataset_name}.{name}: {', '.join(parsed_formats)}.",
                        "row_refs": [],
                        "suggested_correction": "Normalize all dates to a single format.",
                    }
                )

        if inferred in {"integer", "number"}:
            numeric = pd.to_numeric(series, errors="coerce")
            bad = series[~series.map(_is_blank) & numeric.isna()]
            if len(bad):
                invalid_cells += int(len(bad))
                issues.append(
                    {
                        "issue_type": "invalid_numeric",
                        "severity": "high",
                        "column_name": name,
                        "description": f"{len(bad)} non-numeric value(s) in {dataset_name}.{name}.",
                        "row_refs": [int(i) for i in bad.index.tolist()[:20]],
                        "suggested_correction": "Correct or reject non-numeric values.",
                    }
                )
            if any(token in name.lower() for token in ("amount", "fee", "payment", "price")):
                negatives = numeric[numeric < 0]
                if len(negatives):
                    invalid_cells += int(len(negatives))
                    issues.append(
                        {
                            "issue_type": "invalid_amount",
                            "severity": "high",
                            "column_name": name,
                            "description": f"{len(negatives)} negative amount(s) in {dataset_name}.{name}.",
                            "row_refs": [int(i) for i in negatives.index.tolist()[:20]],
                            "suggested_correction": "Payment and fee amounts should be zero or positive.",
                        }
                    )

        if "email" in name.lower():
            bad_email = []
            for idx, value in series.items():
                if _is_blank(value):
                    continue
                if not EMAIL_RE.match(str(value).strip()):
                    bad_email.append(int(idx))
            if bad_email:
                invalid_cells += len(bad_email)
                issues.append(
                    {
                        "issue_type": "invalid_email",
                        "severity": "medium",
                        "column_name": name,
                        "description": f"{len(bad_email)} invalid email value(s) in {dataset_name}.{name}.",
                        "row_refs": bad_email[:20],
                        "suggested_correction": "Correct email format or leave blank if unknown.",
                    }
                )

        if "phone" in name.lower():
            bad_phone = []
            for idx, value in series.items():
                if _is_blank(value):
                    continue
                if not PHONE_RE.match(str(value).strip()):
                    bad_phone.append(int(idx))
            if bad_phone:
                invalid_cells += len(bad_phone)
                issues.append(
                    {
                        "issue_type": "invalid_phone",
                        "severity": "low",
                        "column_name": name,
                        "description": f"{len(bad_phone)} unexpected phone value(s) in {dataset_name}.{name}.",
                        "row_refs": bad_phone[:20],
                        "suggested_correction": "Normalize phone numbers to a single format.",
                    }
                )

        if series.dtype == object or inferred == "string":
            values = [str(v).strip() for v in series.dropna() if not _is_blank(v)]
            lowered = {v.lower() for v in values}
            if 1 < len(lowered) < len(set(values)):
                issues.append(
                    {
                        "issue_type": "inconsistent_naming",
                        "severity": "medium",
                        "column_name": name,
                        "description": f"Inconsistent casing or naming in {dataset_name}.{name}.",
                        "row_refs": [],
                        "suggested_correction": "Map values to a canonical vocabulary after review.",
                    }
                )

        possible_pk = bool(id_like and unique_count == row_count and null_count == 0 and row_count > 0)
        columns_out.append(
            {
                "name": name,
                "inferred_type": inferred,
                "null_count": null_count,
                "unique_count": unique_count,
                "sample_values": samples,
                "possible_primary_key": possible_pk,
                "stats": stats,
            }
        )

    total_cells = max(row_count * col_count, 1)
    completeness = 1 - (missing_cells / total_cells)
    uniqueness = 1 - (duplicate_rows / max(row_count, 1))
    validity = 1 - (invalid_cells / total_cells)
    quality_score = round(max(0.0, min(100.0, (0.4 * completeness + 0.3 * uniqueness + 0.3 * validity) * 100)), 2)

    return {
        "dataset_name": dataset_name,
        "row_count": row_count,
        "column_count": col_count,
        "missing_values": missing_cells,
        "duplicate_records": duplicate_rows,
        "invalid_records": invalid_cells,
        "quality_score": quality_score,
        "quality_formula": "0.4*completeness + 0.3*uniqueness + 0.3*validity, scaled to 0-100",
        "columns": columns_out,
        "issues": issues,
        "possible_primary_keys": [c["name"] for c in columns_out if c["possible_primary_key"]],
    }


def detect_referential_issues(datasets: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    frames = {name.lower(): df for name, df in datasets.items()}

    def colset(df: pd.DataFrame, column: str) -> set[str]:
        if column not in df.columns:
            return set()
        return {str(v).strip() for v in df[column].dropna() if str(v).strip()}

    patients = next((df for name, df in frames.items() if "patient" in name), None)
    doctors = next((df for name, df in frames.items() if "doctor" in name), None)
    appointments = next((df for name, df in frames.items() if "appoint" in name), None)
    billing = next((df for name, df in frames.items() if "bill" in name or "invoice" in name), None)

    if patients is not None and appointments is not None and "patient_id" in appointments.columns:
        parent = colset(patients, "patient_id")
        orphans = []
        for idx, value in appointments["patient_id"].items():
            if _is_blank(value):
                continue
            if str(value).strip() not in parent:
                orphans.append(int(idx))
        if orphans:
            issues.append(
                {
                    "issue_type": "orphaned_foreign_key",
                    "severity": "high",
                    "column_name": "patient_id",
                    "description": f"{len(orphans)} appointment row(s) reference patient_id values missing from the patient dataset.",
                    "row_refs": orphans[:20],
                    "suggested_correction": "Repair or quarantine orphaned appointment records.",
                    "dataset_name": "appointments",
                }
            )

    if doctors is not None and appointments is not None:
        if "doctor_id" not in appointments.columns and "doctor_name" in appointments.columns:
            issues.append(
                {
                    "issue_type": "missing_foreign_key",
                    "severity": "high",
                    "column_name": "doctor_name",
                    "description": "Appointments store doctor_name without a doctor_id, so a reliable foreign key cannot be established automatically.",
                    "row_refs": [],
                    "suggested_correction": "Ask a reviewer whether doctor_name should be resolved to doctors.doctor_id.",
                    "dataset_name": "appointments",
                }
            )
            doctor_names = {n.lower() for n in colset(doctors, "doctor_name")}
            unmatched = []
            for idx, value in appointments["doctor_name"].items():
                if _is_blank(value):
                    unmatched.append(int(idx))
                    continue
                if str(value).strip().lower() not in doctor_names:
                    unmatched.append(int(idx))
            if unmatched:
                issues.append(
                    {
                        "issue_type": "unmatched_reference",
                        "severity": "high",
                        "column_name": "doctor_name",
                        "description": f"{len(unmatched)} appointment row(s) have missing or unmatched doctor_name values.",
                        "row_refs": unmatched[:20],
                        "suggested_correction": "Resolve doctor names to identifiers or flag unmatched rows.",
                        "dataset_name": "appointments",
                    }
                )

    if patients is not None and billing is not None and "patient_id" in billing.columns:
        parent = colset(patients, "patient_id")
        orphans = [
            int(idx)
            for idx, value in billing["patient_id"].items()
            if not _is_blank(value) and str(value).strip() not in parent
        ]
        if orphans:
            issues.append(
                {
                    "issue_type": "orphaned_foreign_key",
                    "severity": "high",
                    "column_name": "patient_id",
                    "description": f"{len(orphans)} billing row(s) reference patient_id values missing from the patient dataset.",
                    "row_refs": orphans[:20],
                    "suggested_correction": "Repair or quarantine orphaned billing records.",
                    "dataset_name": "billing",
                }
            )

    dept_values: dict[str, set[str]] = {}
    for name, df in frames.items():
        for column in df.columns:
            if "department" in str(column).lower():
                dept_values[f"{name}.{column}"] = {str(v).strip() for v in df[column].dropna() if str(v).strip()}
    if len(dept_values) >= 2:
        canonical = set()
        for values in dept_values.values():
            canonical |= {v.lower() for v in values}
        raw = set()
        for values in dept_values.values():
            raw |= values
        if len(raw) > len(canonical):
            issues.append(
                {
                    "issue_type": "inconsistent_department_names",
                    "severity": "medium",
                    "column_name": "department_name",
                    "description": "Department labels use inconsistent casing or spelling across datasets.",
                    "row_refs": [],
                    "suggested_correction": "Normalize department names to the departments reference list.",
                    "dataset_name": "cross_dataset",
                }
            )
    return issues
