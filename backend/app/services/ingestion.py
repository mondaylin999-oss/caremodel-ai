from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".csv", ".xlsx", ".json", ".txt"}
DATASET_EXTENSIONS = {".csv", ".xlsx", ".json"}


def classify_file(filename: str) -> tuple[str, str]:
    ext = Path(filename).suffix.lower()
    name = filename.lower()
    if ext in DATASET_EXTENSIONS:
        kind = "dataset"
    else:
        kind = "document"
    if "requirement" in name:
        classification = "business_requirements"
    elif "dictionary" in name:
        classification = "data_dictionary"
    elif "patient" in name:
        classification = "patient_dataset"
    elif "doctor" in name:
        classification = "doctor_dataset"
    elif "appoint" in name:
        classification = "appointment_dataset"
    elif "bill" in name or "invoice" in name:
        classification = "billing_dataset"
    elif "depart" in name:
        classification = "department_dataset"
    elif "service" in name:
        classification = "service_dataset"
    elif kind == "dataset":
        classification = "tabular_dataset"
    else:
        classification = "supporting_document"
    return kind, classification


def extract_text(path: Path, extension: str) -> tuple[str, list[str]]:
    warnings: list[str] = []
    ext = extension.lower()
    try:
        if ext == ".txt":
            return path.read_text(encoding="utf-8", errors="replace"), warnings
        if ext == ".json":
            raw = path.read_text(encoding="utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
                return json.dumps(parsed, indent=2)[:20000], warnings
            except json.JSONDecodeError:
                warnings.append("JSON could not be parsed; raw text retained.")
                return raw[:20000], warnings
        if ext == ".csv":
            df = pd.read_csv(path)
            preview = df.head(8).to_csv(index=False)
            return f"CSV columns: {', '.join(map(str, df.columns))}\nRows: {len(df)}\n\n{preview}", warnings
        if ext == ".xlsx":
            df = pd.read_excel(path)
            preview = df.head(8).to_csv(index=False)
            return f"XLSX columns: {', '.join(map(str, df.columns))}\nRows: {len(df)}\n\n{preview}", warnings
        if ext == ".docx":
            from docx import Document

            doc = Document(str(path))
            text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
            if not text.strip():
                warnings.append("DOCX contained no extractable paragraph text.")
            return text, warnings
        if ext == ".pdf":
            import fitz

            doc = fitz.open(str(path))
            pages = [page.get_text() for page in doc]
            text = "\n".join(pages).strip()
            if not text:
                warnings.append("PDF contained no extractable text.")
            return text, warnings
    except Exception as exc:  # noqa: BLE001
        warnings.append(f"Extraction failed: {exc}")
        return "", warnings
    warnings.append(f"Unsupported extension: {ext}")
    return "", warnings


def load_dataframe(path: Path, extension: str) -> pd.DataFrame:
    ext = extension.lower()
    if ext == ".csv":
        return pd.read_csv(path)
    if ext == ".xlsx":
        return pd.read_excel(path)
    if ext == ".json":
        return pd.read_json(path)
    raise ValueError(f"Not a tabular dataset: {ext}")
