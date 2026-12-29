from __future__ import annotations

from pathlib import Path
from typing import Any

from agents.base import BaseAgent
from agents.schemas import AgentResult
from app.services.ingestion import classify_file, extract_text


class IntakeAgent(BaseAgent):
    name = "intake"
    allowed_tools = ("read_uploaded_files", "classify_documents")

    def run(self, context: dict[str, Any]) -> AgentResult:
        files = context.get("files", [])
        inventory = []
        warnings: list[str] = []
        extracted: dict[str, str] = {}
        for item in files:
            path = Path(item["storage_path"])
            kind, classification = classify_file(item["original_filename"])
            text, file_warnings = extract_text(path, item["extension"])
            status = "processed" if text or item["extension"] in {".csv", ".xlsx", ".json"} else "unreadable"
            if status == "unreadable":
                warnings.append(f"{item['original_filename']} could not be read.")
            warnings.extend(file_warnings)
            inventory.append(
                {
                    "file_id": item["id"],
                    "filename": item["original_filename"],
                    "extension": item["extension"],
                    "file_kind": kind,
                    "classification": classification,
                    "processing_status": status,
                    "warnings": file_warnings,
                    "text_chars": len(text),
                }
            )
            extracted[item["id"]] = text
        output = {
            "file_inventory": inventory,
            "document_count": sum(1 for i in inventory if i["file_kind"] == "document"),
            "dataset_count": sum(1 for i in inventory if i["file_kind"] == "dataset"),
            "extracted_text": extracted,
            "user_instruction": context.get("business_request", ""),
            "processing_status": "completed",
            "warnings": warnings,
            "label": "Intake used deterministic file inspection. No files were sent to an external LLM.",
        }
        return AgentResult(
            agent_name=self.name,
            status="completed",
            summary=f"Inventoried {len(inventory)} file(s): {output['document_count']} document(s), {output['dataset_count']} dataset(s).",
            output=output,
            warnings=warnings,
            source="deterministic",
        )
