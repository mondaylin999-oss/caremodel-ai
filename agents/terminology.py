from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from agents.llm import load_prompt
from agents.schemas import AgentResult, TerminologyMapping

SYNONYMS = {
    "date_of_birth": ["patient_dob", "birth_date", "dob", "date_of_birth"],
    "patient_id": ["patient_id", "patientid", "pat_id"],
    "doctor_name": ["doctor_name", "physician_name", "clinician_name"],
    "department_name": ["department_name", "department", "dept_name"],
    "phone_number": ["phone_number", "phone", "contact_number"],
}


class TerminologyAgent(BaseAgent):
    name = "terminology"
    allowed_tools = ("read_column_names",)

    def run(self, context: dict[str, Any]) -> AgentResult:
        profiles = context.get("profiling", {}).get("profiles", [])
        columns: list[tuple[str, str]] = []
        for profile in profiles:
            for col in profile.get("columns", []):
                columns.append((profile.get("dataset_name", ""), col["name"]))

        mappings = []
        for canonical, aliases in SYNONYMS.items():
            found = [
                {"dataset": ds, "column": col}
                for ds, col in columns
                if col.lower() in aliases or col.lower() == canonical
            ]
            if found:
                mappings.append(
                    {
                        "canonical_concept": canonical,
                        "matched_fields": found,
                        "equivalence": "supported" if all(item["column"].lower() in aliases for item in found) else "guess",
                        "note": "Name-based mapping only; not a standards certification.",
                    }
                )

        status_fields = [
            {"dataset": ds, "column": col}
            for ds, col in columns
            if col.lower() == "status"
        ]
        ambiguous = []
        if len({item["dataset"] for item in status_fields}) >= 2:
            ambiguous.append(
                {
                    "field": "status",
                    "occurrences": status_fields,
                    "reason": "The same column name appears in multiple datasets and may represent different lifecycle states.",
                    "supported": False,
                }
            )

        live = None
        if not self.llm.demo_mode:
            live = self.llm.complete_json(
                load_prompt("terminology.txt"),
                str({"columns": columns, "mappings": mappings, "ambiguous": ambiguous})[:6000],
            )
        payload = TerminologyMapping(
            mappings=mappings,
            ambiguous_fields=ambiguous,
            notes=[
                "Mappings are semantic suggestions for data engineering.",
                "No HL7 FHIR, ICD, SNOMED CT, or other standards compliance is claimed.",
            ],
            standards_claimed=False,
            source="demo_deterministic" if self.llm.demo_mode else "hybrid",
        )
        if live:
            try:
                payload = TerminologyMapping.model_validate({**live, "standards_claimed": False, "source": "live_llm"})
            except Exception:
                pass

        output = payload.model_dump()
        output["label"] = (
            "Demo mode: terminology mapping used a deterministic synonym table."
            if self.llm.demo_mode
            else "Terminology mapping used a configured LLM with deterministic fallback."
        )
        return AgentResult(
            agent_name=self.name,
            status="completed",
            summary=f"Produced {len(mappings)} terminology mapping(s) and {len(ambiguous)} ambiguous field group(s).",
            output=output,
            source=payload.source,  # type: ignore[arg-type]
            requires_human_review=bool(ambiguous),
        )
