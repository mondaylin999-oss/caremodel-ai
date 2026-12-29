from __future__ import annotations

import re
from typing import Any

from agents.base import BaseAgent
from agents.llm import load_prompt
from agents.schemas import AgentResult, RequirementAnalysis, RequirementItem

ENTITY_HINTS = {
    "patient": "Patient",
    "doctor": "Doctor",
    "physician": "Doctor",
    "department": "Department",
    "appointment": "Appointment",
    "service": "Service",
    "billing": "Invoice",
    "invoice": "Invoice",
    "payment": "Payment",
}


class RequirementAnalystAgent(BaseAgent):
    name = "requirement_analyst"
    allowed_tools = ("read_extracted_text",)

    def run(self, context: dict[str, Any]) -> AgentResult:
        texts = []
        intake = context.get("intake", {})
        extracted = intake.get("extracted_text", {})
        inventory = {item["file_id"]: item for item in intake.get("file_inventory", [])}
        preferred = []
        for file_id, text in extracted.items():
            meta = inventory.get(file_id, {})
            if meta.get("classification") == "business_requirements" or meta.get("file_kind") == "document":
                preferred.append((meta.get("filename", file_id), text, meta.get("extension", "")))
        # Prefer one requirements source so DOCX and PDF copies are not double-counted.
        preferred.sort(key=lambda item: (0 if str(item[0]).endswith(".docx") else 1 if str(item[0]).endswith(".txt") else 2))
        seen_req = False
        for filename, text, _ext in preferred:
            is_req = "requirement" in str(filename).lower()
            if is_req and seen_req:
                continue
            if is_req:
                seen_req = True
            texts.append((filename, text))
        if context.get("business_request"):
            texts.append(("user_request", context["business_request"]))
        combined = "\n\n".join(f"[{name}]\n{text}" for name, text in texts)

        live = None
        if not self.llm.demo_mode:
            live = self.llm.complete_json(load_prompt("requirement_analyst.txt"), combined[:8000])

        analysis = self._deterministic(combined, texts)
        source = "demo_deterministic" if self.llm.demo_mode else "hybrid"
        if live:
            try:
                parsed = RequirementAnalysis.model_validate({**live, "source": "live_llm"})
                analysis = parsed
                source = "live_llm"
            except Exception:
                source = "hybrid"

        output = analysis.model_dump()
        output["label"] = (
            "Demo mode: requirements were extracted with deterministic rules, not a live LLM."
            if self.llm.demo_mode
            else "Requirement analysis used a configured LLM with deterministic fallback."
        )
        return AgentResult(
            agent_name=self.name,
            status="completed",
            summary=f"Extracted {len(analysis.requirements)} requirement(s) and {len(analysis.contradictions)} contradiction(s).",
            output=output,
            source=source,  # type: ignore[arg-type]
            requires_human_review=bool(analysis.contradictions),
        )

    def _deterministic(self, combined: str, texts: list[tuple[str, str]]) -> RequirementAnalysis:
        requirements: list[RequirementItem] = []
        for source, text in texts:
            for raw in re.split(r"[\n\r]+", text):
                line = raw.strip(" -\t")
                if len(line) < 40:
                    continue
                if re.match(r"^\d+(\.\d+)*\s+", line) or line.lower().startswith("the system") or "shall" in line.lower() or "must" in line.lower():
                    requirements.append(
                        RequirementItem(
                            category="functional",
                            text=re.sub(r"^\d+(\.\d+)*\s+", "", line),
                            source=source,
                            confidence=0.86,
                            is_assumption=False,
                        )
                    )
        if not requirements and combined.strip():
            requirements.append(
                RequirementItem(
                    category="functional",
                    text=combined.strip()[:400],
                    source="combined_documents",
                    confidence=0.55,
                    is_assumption=True,
                )
            )

        lowered = combined.lower()
        entities = sorted({label for hint, label in ENTITY_HINTS.items() if hint in lowered})
        relationships = []
        if "patient" in lowered and "appointment" in lowered:
            relationships.append(
                {
                    "from_entity": "Patient",
                    "to_entity": "Appointment",
                    "cardinality": "one-to-many",
                    "evidence": "Patients can book multiple appointments.",
                    "uncertain": False,
                }
            )
        if "doctor" in lowered and "department" in lowered:
            relationships.append(
                {
                    "from_entity": "Department",
                    "to_entity": "Doctor",
                    "cardinality": "one-to-many",
                    "evidence": "Each doctor belongs to a department.",
                    "uncertain": False,
                }
            )
        if "doctor" in lowered and "appointment" in lowered:
            relationships.append(
                {
                    "from_entity": "Doctor",
                    "to_entity": "Appointment",
                    "cardinality": "one-to-many",
                    "evidence": "Each appointment is associated with one doctor.",
                    "uncertain": "doctor_name" in lowered and "identifier" in lowered,
                }
            )
        if "invoice" in lowered or "billing" in lowered:
            relationships.append(
                {
                    "from_entity": "Patient",
                    "to_entity": "Invoice",
                    "cardinality": "one-to-many",
                    "evidence": "Billing shall produce invoices.",
                    "uncertain": False,
                }
            )
        if "payment" in lowered:
            relationships.append(
                {
                    "from_entity": "Invoice",
                    "to_entity": "Payment",
                    "cardinality": "one-to-many",
                    "evidence": "An invoice may receive one or more payments.",
                    "uncertain": False,
                }
            )

        contradictions = []
        multi = "multiple appointments per day" in lowered
        single = "only one appointment per day" in lowered or "one appointment per patient per day" in lowered
        if multi and single:
            contradictions.append(
                {
                    "id": "appointment_frequency_conflict",
                    "statements": [
                        "Patients can have multiple appointments per day when clinically needed.",
                        "A patient may have only one appointment per day.",
                    ],
                    "why_it_matters": "The appointment uniqueness constraint cannot be generated safely until the conflict is resolved.",
                }
            )

        missing = []
        if "status" in lowered:
            missing.append("The meaning of status fields is not formally defined.")
        if "doctor_name" in lowered:
            missing.append("Appointments may lack a reliable doctor identifier.")

        assumptions = [
            "Synthetic demonstration documents describe CareBridge Medical Center only.",
            "No clinical diagnosis rules are inferred from operational text.",
        ]
        rules = []
        if "zero or positive" in lowered:
            rules.append("Payment amounts must be zero or positive.")
        if "belongs to exactly one department" in lowered:
            rules.append("Each doctor belongs to exactly one department.")

        return RequirementAnalysis(
            requirements=requirements[:40],
            entities=entities,
            relationships=relationships,
            business_rules=rules,
            contradictions=contradictions,
            missing_information=missing,
            assumptions=assumptions,
            source="demo_deterministic",
        )
