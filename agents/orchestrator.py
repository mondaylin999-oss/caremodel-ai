from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable

from sqlalchemy.orm import Session

from agents.correction import CorrectionAgent
from agents.dataset_profiler import DatasetProfilerAgent
from agents.documentation import DocumentationAgent
from agents.human_review import HumanReviewAgent
from agents.intake import IntakeAgent
from agents.llm import LLMClient
from agents.model_architect import ModelArchitectAgent
from agents.requirement_analyst import RequirementAnalystAgent
from agents.schemas import AgentResult
from agents.terminology import TerminologyAgent
from agents.validation import ValidationAgent
from app.models import (
    AgentMessage,
    AgentRun,
    DataModel,
    Dataset,
    DatasetColumn,
    DatasetQualityIssue,
    GeneratedReport,
    GeneratedSchema,
    HumanReviewRequest,
    IdentifiedEntity,
    IdentifiedRelationship,
    ModelAttribute,
    ModelEntity,
    ModelRelationship,
    Project,
    ProjectFile,
    Requirement,
    ValidationIssue,
    ValidationRun,
    WorkflowExecution,
)
from app.services.audit import write_audit
from app.services.ingestion import classify_file

MAX_AGENT_RETRIES = 2
STEP_ORDER = [
    "intake",
    "requirement_analyst",
    "dataset_profiler",
    "terminology",
    "model_architect",
    "validation",
    "correction",
    "human_review",
    "documentation",
]


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class WorkflowOrchestrator:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.llm = LLMClient()
        self.agents = {
            "intake": IntakeAgent(self.llm),
            "requirement_analyst": RequirementAnalystAgent(self.llm),
            "dataset_profiler": DatasetProfilerAgent(self.llm),
            "terminology": TerminologyAgent(self.llm),
            "model_architect": ModelArchitectAgent(self.llm),
            "validation": ValidationAgent(self.llm),
            "correction": CorrectionAgent(self.llm),
            "human_review": HumanReviewAgent(self.llm),
            "documentation": DocumentationAgent(self.llm),
        }

    def start(self, project: Project, workflow: WorkflowExecution) -> WorkflowExecution:
        context = self._load_context(project, workflow)
        workflow.status = "running"
        workflow.demo_mode = self.llm.demo_mode
        workflow.current_step = "intake"
        self.db.commit()
        return self._run_from(project, workflow, context, start_step="intake")

    def resume(self, project: Project, workflow: WorkflowExecution) -> WorkflowExecution:
        context = self._load_context(project, workflow)
        if workflow.state_json:
            for key, value in workflow.state_json.items():
                if key != "files":
                    context[key] = value
        pending = (
            self.db.query(HumanReviewRequest)
            .filter(
                HumanReviewRequest.workflow_id == workflow.id,
                HumanReviewRequest.status == "pending",
            )
            .count()
        )
        if pending:
            workflow.status = "requires_human_review"
            workflow.current_step = "human_review"
            self.db.commit()
            return workflow
        workflow.status = "running"
        self.db.commit()
        # Apply decisions, regenerate, revalidate, then document.
        return self._run_from(project, workflow, context, start_step="model_architect")

    def _run_from(
        self,
        project: Project,
        workflow: WorkflowExecution,
        context: dict[str, Any],
        start_step: str,
    ) -> WorkflowExecution:
        started = False
        for step in STEP_ORDER:
            if step == start_step:
                started = True
            if not started:
                continue
            workflow.current_step = step
            self.db.commit()
            result = self._execute_agent(workflow, step, context)
            context[self._context_key(step)] = result.output
            self._persist_step(project, workflow, step, result)
            workflow.llm_calls = self.llm.calls
            workflow.state_json = self._public_state(context)
            self.db.commit()

            if step == "correction" and result.output.get("revised") and workflow.correction_cycles < 2:
                workflow.correction_cycles = int(result.output.get("cycles", workflow.correction_cycles + 1))
                context["correction_cycles"] = workflow.correction_cycles
                regen = self._execute_agent(workflow, "model_architect", context)
                context["model"] = regen.output
                self._persist_step(project, workflow, "model_architect", regen)
                reval = self._execute_agent(workflow, "validation", context)
                context["validation"] = reval.output
                self._persist_step(project, workflow, "validation", reval)
                continue

            if result.status == "failed" and step not in {"validation", "correction"}:
                workflow.status = "failed"
                workflow.error_message = result.summary
                project.status = "failed"
                self.db.commit()
                return workflow

            if step == "human_review" and result.requires_human_review:
                workflow.status = "requires_human_review"
                project.status = "review"
                self.db.commit()
                return workflow

        workflow.status = "completed"
        workflow.current_step = "completed"
        project.status = "completed"
        self.db.commit()
        return workflow

    def _execute_agent(self, workflow: WorkflowExecution, step: str, context: dict[str, Any]) -> AgentResult:
        last_error = ""
        last_result: AgentResult | None = None
        for attempt in range(1, MAX_AGENT_RETRIES + 2):
            run = AgentRun(
                workflow_id=workflow.id,
                agent_name=step,
                status="running",
                input_json={"step": step, "attempt": attempt},
                attempt=attempt,
                started_at=utcnow(),
            )
            self.db.add(run)
            self.db.flush()
            try:
                result = self.agents[step].run(context)
                last_result = result
                run.status = result.status
                run.output_json = result.model_dump()
                run.finished_at = utcnow()
                self.db.add(AgentMessage(agent_run_id=run.id, role="system", content=result.summary))
                self.db.commit()
                # A completed check that found problems is a real result, not a crash.
                if result.status != "failed" or step in {"validation", "correction"}:
                    return result
                last_error = result.summary
            except Exception as exc:  # noqa: BLE001
                last_error = str(exc)
                run.status = "failed"
                run.error_message = last_error
                run.finished_at = utcnow()
                self.db.commit()
            workflow.retry_count += 1
            self.db.commit()
        if last_result is not None:
            return last_result
        return AgentResult(
            agent_name=step,
            status="failed",
            summary=f"{step} failed after retries: {last_error}",
            output={"error": last_error},
            source="deterministic",
        )

    def _load_context(self, project: Project, workflow: WorkflowExecution) -> dict[str, Any]:
        files = self.db.query(ProjectFile).filter(ProjectFile.project_id == project.id).all()
        file_payload = []
        for item in files:
            kind, classification = classify_file(item.original_filename)
            file_payload.append(
                {
                    "id": item.id,
                    "original_filename": item.original_filename,
                    "storage_path": item.storage_path,
                    "extension": item.extension,
                    "file_kind": item.file_kind or kind,
                    "classification": item.classification or classification,
                }
            )
        decisions = {}
        restored: dict[str, Any] = {}
        if workflow.state_json and isinstance(workflow.state_json, dict):
            decisions = workflow.state_json.get("human_decisions", {}) or {}
            restored = {k: v for k, v in workflow.state_json.items() if k not in {"files", "human_decisions"}}
        payload = {
            "project_id": project.id,
            "business_request": project.business_request,
            "files": file_payload,
            "human_decisions": decisions,
            "correction_cycles": workflow.correction_cycles,
        }
        payload.update(restored)
        payload["human_decisions"] = decisions
        return payload

    def _persist_step(self, project: Project, workflow: WorkflowExecution, step: str, result: AgentResult) -> None:
        output = result.output
        if step == "intake":
            for item in output.get("file_inventory", []):
                file_row = self.db.get(ProjectFile, item["file_id"])
                if not file_row:
                    continue
                file_row.file_kind = item["file_kind"]
                file_row.classification = item["classification"]
                file_row.processing_status = item["processing_status"]
                file_row.warnings = item.get("warnings") or []
                file_row.extracted_text = (output.get("extracted_text") or {}).get(item["file_id"], "")[:20000]
        elif step == "requirement_analyst":
            self.db.query(Requirement).filter(Requirement.project_id == project.id).delete()
            self.db.query(IdentifiedEntity).filter(IdentifiedEntity.project_id == project.id).delete()
            self.db.query(IdentifiedRelationship).filter(IdentifiedRelationship.project_id == project.id).delete()
            for req in output.get("requirements", []):
                self.db.add(
                    Requirement(
                        project_id=project.id,
                        category=req.get("category", "functional"),
                        text=req.get("text", ""),
                        source=req.get("source", ""),
                        confidence=float(req.get("confidence", 0.7)),
                        is_assumption=bool(req.get("is_assumption")),
                    )
                )
            for name in output.get("entities", []):
                self.db.add(IdentifiedEntity(project_id=project.id, name=name, description=f"Identified entity {name}", evidence=["requirement analysis"], confidence=0.8))
            for rel in output.get("relationships", []):
                self.db.add(
                    IdentifiedRelationship(
                        project_id=project.id,
                        from_entity=rel.get("from_entity", ""),
                        to_entity=rel.get("to_entity", ""),
                        cardinality=rel.get("cardinality", "one-to-many"),
                        evidence=[rel.get("evidence", "")],
                        confidence=0.75,
                        uncertain=bool(rel.get("uncertain")),
                    )
                )
        elif step == "dataset_profiler":
            for profile in output.get("profiles", []):
                dataset = (
                    self.db.query(Dataset)
                    .filter(Dataset.project_id == project.id, Dataset.file_id == profile.get("file_id"))
                    .one_or_none()
                )
                if dataset is None:
                    dataset = Dataset(project_id=project.id, file_id=profile.get("file_id"), name=profile.get("dataset_name", "dataset"))
                    self.db.add(dataset)
                    self.db.flush()
                dataset.row_count = profile.get("row_count", 0)
                dataset.column_count = profile.get("column_count", 0)
                dataset.quality_score = profile.get("quality_score")
                dataset.profile_json = profile
                self.db.query(DatasetColumn).filter(DatasetColumn.dataset_id == dataset.id).delete()
                self.db.query(DatasetQualityIssue).filter(DatasetQualityIssue.dataset_id == dataset.id).delete()
                for col in profile.get("columns", []):
                    self.db.add(
                        DatasetColumn(
                            dataset_id=dataset.id,
                            name=col["name"],
                            inferred_type=col.get("inferred_type", "string"),
                            null_count=col.get("null_count", 0),
                            unique_count=col.get("unique_count", 0),
                            sample_values=col.get("sample_values", []),
                            stats_json=col.get("stats"),
                        )
                    )
                for issue in profile.get("issues", []):
                    self.db.add(
                        DatasetQualityIssue(
                            dataset_id=dataset.id,
                            issue_type=issue.get("issue_type", "unknown"),
                            severity=issue.get("severity", "medium"),
                            column_name=issue.get("column_name"),
                            description=issue.get("description", ""),
                            row_refs=issue.get("row_refs", []),
                            suggested_correction=issue.get("suggested_correction", ""),
                        )
                    )
            datasets = self.db.query(Dataset).filter(Dataset.project_id == project.id).all()
            by_name = {d.name.lower(): d for d in datasets}
            fallback = datasets[0] if datasets else None
            for issue in output.get("cross_dataset_issues", []):
                hint = str(issue.get("dataset_name") or "").lower()
                target = next((d for name, d in by_name.items() if hint and hint in name), fallback)
                if not target:
                    continue
                self.db.add(
                    DatasetQualityIssue(
                        dataset_id=target.id,
                        issue_type=issue.get("issue_type", "cross_dataset"),
                        severity=issue.get("severity", "medium"),
                        column_name=issue.get("column_name"),
                        description=issue.get("description", ""),
                        row_refs=issue.get("row_refs", []),
                        suggested_correction=issue.get("suggested_correction", ""),
                    )
                )
        elif step == "model_architect":
            model = DataModel(
                project_id=project.id,
                version=(self.db.query(DataModel).filter(DataModel.project_id == project.id).count() + 1),
                status="draft",
                name=output.get("model", {}).get("name", "Proposed model"),
                mermaid=output.get("mermaid", ""),
                sqlalchemy_code=output.get("sqlalchemy_code", ""),
                data_dictionary=output.get("data_dictionary"),
                model_json=output.get("model"),
            )
            self.db.add(model)
            self.db.flush()
            self.db.add(
                GeneratedSchema(
                    model_id=model.id,
                    dialect="postgresql",
                    sql_text=output.get("sql", ""),
                    sqlalchemy_code=output.get("sqlalchemy_code", ""),
                    alembic_script=output.get("alembic_script", ""),
                )
            )
            for entity in output.get("model", {}).get("entities", []):
                entity_row = ModelEntity(
                    model_id=model.id,
                    name=entity.get("name", ""),
                    description=entity.get("description", ""),
                    source_evidence=entity.get("source_evidence", []),
                    confidence=float(entity.get("confidence", 0.7)),
                )
                self.db.add(entity_row)
                self.db.flush()
                for attr in entity.get("attributes", []):
                    self.db.add(
                        ModelAttribute(
                            entity_id=entity_row.id,
                            name=attr.get("name", ""),
                            data_type=attr.get("data_type", "VARCHAR(255)"),
                            is_primary_key=bool(attr.get("is_primary_key")),
                            is_foreign_key=bool(attr.get("is_foreign_key")),
                            nullable=bool(attr.get("nullable", True)),
                            constraints=attr.get("constraints", []),
                            source_evidence=attr.get("source_evidence", []),
                            uncertainty=attr.get("uncertainty", "supported"),
                        )
                    )
            for rel in output.get("model", {}).get("relationships", []):
                self.db.add(
                    ModelRelationship(
                        model_id=model.id,
                        from_entity=rel.get("from_entity", ""),
                        to_entity=rel.get("to_entity", ""),
                        from_attribute=rel.get("from_attribute", ""),
                        to_attribute=rel.get("to_attribute", ""),
                        cardinality=rel.get("cardinality", "one-to-many"),
                        uncertain=bool(rel.get("uncertain")),
                        evidence=rel.get("evidence", []),
                    )
                )
            context_model_id = model.id
            output["model_id"] = context_model_id
        elif step == "validation":
            latest = (
                self.db.query(DataModel)
                .filter(DataModel.project_id == project.id)
                .order_by(DataModel.created_at.desc())
                .first()
            )
            if latest:
                run = ValidationRun(
                    model_id=latest.id,
                    status="completed",
                    passed=bool(output.get("passed")),
                    summary=output,
                )
                self.db.add(run)
                self.db.flush()
                for check in output.get("checks", []):
                    self.db.add(
                        ValidationIssue(
                            validation_run_id=run.id,
                            check_name=check.get("check_name", ""),
                            severity=check.get("severity", "medium"),
                            passed=bool(check.get("passed")),
                            details=check.get("details", ""),
                            evidence=check.get("evidence"),
                        )
                    )
                latest.status = "validated" if output.get("passed") else "needs_correction"
        elif step == "human_review":
            existing_codes = {
                (req.title, req.status)
                for req in self.db.query(HumanReviewRequest).filter(HumanReviewRequest.workflow_id == workflow.id).all()
            }
            for req in output.get("requests", []):
                already = (
                    self.db.query(HumanReviewRequest)
                    .filter(
                        HumanReviewRequest.workflow_id == workflow.id,
                        HumanReviewRequest.title == req.get("title"),
                    )
                    .first()
                )
                if already:
                    continue
                self.db.add(
                    HumanReviewRequest(
                        project_id=project.id,
                        workflow_id=workflow.id,
                        title=req.get("title", "Review required"),
                        question=req.get("question", ""),
                        why_it_matters=req.get("why_it_matters", ""),
                        options_json=req.get("options", []),
                        evidence=req.get("evidence", []),
                        consequences=req.get("consequences", ""),
                        status="pending",
                    )
                )
        elif step == "documentation":
            self.db.add(GeneratedReport(project_id=project.id, report_type="engineering", content=output))

        write_audit(
            self.db,
            action=f"agent.{step}.{result.status}",
            organization_id=project.organization_id,
            resource_type="workflow",
            resource_id=workflow.id,
            details={"summary": result.summary, "source": result.source},
        )
        self.db.flush()

    def _context_key(self, step: str) -> str:
        return {
            "intake": "intake",
            "requirement_analyst": "requirements",
            "dataset_profiler": "profiling",
            "terminology": "terminology",
            "model_architect": "model",
            "validation": "validation",
            "correction": "correction",
            "human_review": "human_review",
            "documentation": "documentation",
        }[step]

    def _public_state(self, context: dict[str, Any]) -> dict[str, Any]:
        hidden = {"files"}
        state = {k: v for k, v in context.items() if k not in hidden}
        # Avoid storing full extracted document text twice.
        if "intake" in state and isinstance(state["intake"], dict):
            intake = dict(state["intake"])
            intake.pop("extracted_text", None)
            state["intake"] = intake
        return state
