from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from agents.schemas import AgentResult


class HumanReviewAgent(BaseAgent):
    name = "human_review"
    allowed_tools = ("read_uncertainties", "create_review_requests")

    def run(self, context: dict[str, Any]) -> AgentResult:
        requests: list[dict[str, Any]] = []
        requirements = context.get("requirements", {})
        profiling = context.get("profiling", {})
        terminology = context.get("terminology", {})
        validation = context.get("validation", {})
        decisions = context.get("human_decisions", {})

        for contradiction in requirements.get("contradictions", []):
            if "appointment_frequency" not in decisions:
                requests.append(
                    {
                        "code": "appointment_frequency",
                        "title": "Conflicting appointment frequency rules",
                        "question": "Should a patient be allowed multiple appointments per day, or only one appointment per day?",
                        "why_it_matters": contradiction.get("why_it_matters", "The uniqueness constraint depends on this rule."),
                        "options": [
                            {"id": "allow_multiple_per_day", "label": "Allow multiple appointments per patient per day"},
                            {"id": "one_per_day", "label": "Enforce one appointment per patient per day"},
                        ],
                        "evidence": contradiction.get("statements", []),
                        "consequences": "Choosing one-per-day adds a uniqueness constraint that may reject existing source rows.",
                    }
                )

        missing_fk = any(
            issue.get("issue_type") == "missing_foreign_key"
            for issue in profiling.get("cross_dataset_issues", [])
        )
        if missing_fk and "doctor_appointment_link" not in decisions:
            requests.append(
                {
                    "code": "doctor_appointment_link",
                    "title": "Ambiguous doctor relationship on appointments",
                    "question": "Should doctor_name be linked to the existing doctors table using a unique doctor identifier, or should it remain a text field?",
                    "why_it_matters": "Without a reliable identifier, appointment-to-doctor foreign keys cannot be validated deterministically.",
                    "options": [
                        {"id": "resolve_to_doctor_id", "label": "Resolve doctor_name to doctors.doctor_id"},
                        {"id": "keep_text", "label": "Keep doctor_name as a text field"},
                    ],
                    "evidence": [
                        "appointments.csv contains doctor_name and no doctor_id.",
                        "Some doctor_name values do not match the doctors dataset.",
                    ],
                    "consequences": "Resolving names can fail for unmatched or missing doctor values and needs a cleanup plan.",
                }
            )

        if terminology.get("ambiguous_fields") and "status_meaning" not in decisions:
            requests.append(
                {
                    "code": "status_meaning",
                    "title": "Uncertain meaning of status columns",
                    "question": "Should appointment status and billing status be modeled as separate attributes?",
                    "why_it_matters": "A shared status column would mix unrelated lifecycle states.",
                    "options": [
                        {"id": "split_status_fields", "label": "Keep appointment_status and invoice_status as separate fields"},
                        {"id": "shared_status", "label": "Use a shared status vocabulary"},
                    ],
                    "evidence": ["status appears in appointments and billing extracts."],
                    "consequences": "A shared vocabulary could hide whether a value describes attendance or payment.",
                }
            )

        if validation and not validation.get("passed") and int(context.get("correction_cycles", 0)) >= 2:
            requests.append(
                {
                    "code": "validation_escalation",
                    "title": "Validation failed after automatic correction",
                    "question": "Validation still has blocking failures. Approve a manual model revision or keep the current proposal for further editing?",
                    "why_it_matters": "The system will not mark a repeatedly failing model as valid.",
                    "options": [
                        {"id": "manual_edit", "label": "Open the model editor and revise"},
                        {"id": "accept_with_issues", "label": "Keep the proposal and document remaining issues"},
                    ],
                    "evidence": [f.get("details", "") for f in validation.get("blocking_failures", [])],
                    "consequences": "Accepting unresolved failures leaves the model unsuitable for trusted use.",
                }
            )

        pending = [r for r in requests if r["code"] not in decisions]
        output = {
            "requests": pending,
            "resolved_codes": list(decisions.keys()),
            "label": "Human review requests are generated from contradictions, missing identifiers, ambiguous fields, and unresolved validation failures.",
        }
        status = "requires_human_review" if pending else "completed"
        return AgentResult(
            agent_name=self.name,
            status=status,
            summary=f"{len(pending)} review request(s) require a human decision." if pending else "No outstanding human review requests.",
            output=output,
            source="deterministic",
            requires_human_review=bool(pending),
        )
