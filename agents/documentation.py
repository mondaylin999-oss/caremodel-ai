from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from agents.schemas import AgentResult


class DocumentationAgent(BaseAgent):
    name = "documentation"
    allowed_tools = ("read_verified_outputs", "draft_report")

    def run(self, context: dict[str, Any]) -> AgentResult:
        requirements = context.get("requirements", {})
        profiling = context.get("profiling", {})
        model = context.get("model", {})
        validation = context.get("validation", {})
        decisions = context.get("human_decisions", {})
        terminology = context.get("terminology", {})

        report = {
            "title": "CareModel AI engineering report",
            "disclaimer": "This is a data engineering prototype. It is not a certified healthcare system and does not make clinical decisions.",
            "verified_results": {
                "dataset_profiles": [
                    {
                        "dataset_name": p.get("dataset_name"),
                        "row_count": p.get("row_count"),
                        "quality_score": p.get("quality_score"),
                        "issue_count": len(p.get("issues", [])),
                    }
                    for p in profiling.get("profiles", [])
                ],
                "cross_dataset_issues": profiling.get("cross_dataset_issues", []),
                "validation": {
                    "passed": validation.get("passed"),
                    "checks": validation.get("checks", []),
                    "label": validation.get("label"),
                },
            },
            "ai_or_demo_suggestions": {
                "requirements": requirements.get("requirements", []),
                "assumptions": (requirements.get("assumptions", []) + (model.get("model", {}) or {}).get("assumptions", [])),
                "terminology": terminology,
                "modeling_decisions": (model.get("model", {}) or {}).get("decisions", []),
                "mode_label": model.get("label"),
            },
            "human_approved_decisions": decisions,
            "data_dictionary": model.get("data_dictionary"),
            "sql_preview": model.get("sql"),
            "mermaid": model.get("mermaid"),
            "unresolved_assumptions": (model.get("model", {}) or {}).get("assumptions", []),
        }
        return AgentResult(
            agent_name=self.name,
            status="completed",
            summary="Generated the engineering report from verified outputs and labeled suggestions.",
            output=report,
            source="demo_deterministic" if self.llm.demo_mode else "hybrid",
        )
