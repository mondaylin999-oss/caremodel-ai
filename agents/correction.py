from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from agents.schemas import AgentResult

MAX_CORRECTION_CYCLES = 2


class CorrectionAgent(BaseAgent):
    name = "correction"
    allowed_tools = ("read_validation_report", "propose_schema_revision")

    def run(self, context: dict[str, Any]) -> AgentResult:
        validation = context.get("validation", {})
        cycles = int(context.get("correction_cycles", 0))
        if validation.get("passed"):
            return AgentResult(
                agent_name=self.name,
                status="skipped",
                summary="No correction cycle was required because validation passed.",
                output={"revised": False, "cycles": cycles},
                source="deterministic",
            )
        if cycles >= MAX_CORRECTION_CYCLES:
            return AgentResult(
                agent_name=self.name,
                status="requires_human_review",
                summary="Automatic correction limit reached; remaining failures were escalated.",
                output={"revised": False, "cycles": cycles, "escalate": True, "failures": validation.get("blocking_failures", [])},
                source="deterministic",
                requires_human_review=True,
            )

        failures = validation.get("blocking_failures", [])
        proposals = []
        for failure in failures:
            proposals.append(
                {
                    "check_name": failure.get("check_name"),
                    "proposal": "Regenerate the affected entity or constraint from source evidence and re-run deterministic validation.",
                    "details": failure.get("details"),
                }
            )
        return AgentResult(
            agent_name=self.name,
            status="completed",
            summary=f"Proposed {len(proposals)} correction(s) for cycle {cycles + 1}.",
            output={"revised": True, "cycles": cycles + 1, "proposals": proposals, "escalate": False},
            source="deterministic",
        )
