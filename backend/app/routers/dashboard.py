from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.deps import get_current_user, user_org_ids
from app.models import (
    AgentRun,
    DataModel,
    Dataset,
    HumanReviewRequest,
    Project,
    User,
    ValidationRun,
    WorkflowExecution,
)
from app.schemas import DashboardOut

router = APIRouter(tags=["dashboard"])


@router.get("/api/dashboard", response_model=DashboardOut)
def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> DashboardOut:
    settings = get_settings()
    org_ids = user_org_ids(db, user)
    projects = db.query(Project).filter(Project.organization_id.in_(org_ids)).all() if org_ids else []
    project_ids = [p.id for p in projects]
    workflows = db.query(WorkflowExecution).filter(WorkflowExecution.project_id.in_(project_ids)).all() if project_ids else []
    models = db.query(DataModel).filter(DataModel.project_id.in_(project_ids)).all() if project_ids else []
    reviews = (
        db.query(HumanReviewRequest)
        .filter(HumanReviewRequest.project_id.in_(project_ids), HumanReviewRequest.status == "pending")
        .all()
        if project_ids
        else []
    )
    validations = db.query(ValidationRun).filter(ValidationRun.model_id.in_([m.id for m in models])).all() if models else []
    success_rate = None
    if validations:
        success_rate = round(100.0 * sum(1 for v in validations if v.passed) / len(validations), 2)

    recent_runs = []
    if workflows:
        runs = (
            db.query(AgentRun)
            .filter(AgentRun.workflow_id.in_([w.id for w in workflows]))
            .order_by(AgentRun.started_at.desc())
            .limit(8)
            .all()
        )
        recent_runs = [
            {"agent_name": r.agent_name, "status": r.status, "started_at": r.started_at, "workflow_id": r.workflow_id}
            for r in runs
        ]

    datasets = db.query(Dataset).filter(Dataset.project_id.in_(project_ids)).all() if project_ids else []
    scores = [d.quality_score for d in datasets if d.quality_score is not None]
    return DashboardOut(
        total_projects=len(projects),
        active_projects=sum(1 for p in projects if p.status in {"draft", "ready", "running", "review"}),
        completed_workflows=sum(1 for w in workflows if w.status == "completed"),
        pending_reviews=len(reviews),
        generated_models=len(models),
        validation_success_rate=success_rate,
        recent_projects=[
            {"id": p.id, "name": p.name, "status": p.status, "updated_at": p.updated_at, "is_demo": p.is_demo}
            for p in sorted(projects, key=lambda x: x.updated_at, reverse=True)[:6]
        ],
        recent_agent_activity=recent_runs,
        data_quality_overview={
            "dataset_count": len(datasets),
            "average_quality_score": round(sum(scores) / len(scores), 2) if scores else None,
        },
        demo_mode=not settings.live_llm_configured,
        live_llm_configured=settings.live_llm_configured,
    )


@router.get("/api/projects/{project_id}/history")
def project_history(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    from app.deps import get_project_for_user
    from app.models import AuditLog

    project = get_project_for_user(db, user, project_id)
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.organization_id == project.organization_id)
        .order_by(AuditLog.created_at.desc())
        .limit(100)
        .all()
    )
    workflows = (
        db.query(WorkflowExecution)
        .filter(WorkflowExecution.project_id == project_id)
        .order_by(WorkflowExecution.created_at.desc())
        .all()
    )
    return {
        "workflows": [
            {"id": w.id, "status": w.status, "current_step": w.current_step, "created_at": w.created_at, "demo_mode": w.demo_mode}
            for w in workflows
        ],
        "audit_logs": [
            {
                "id": log.id,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "details": log.details,
                "created_at": log.created_at,
            }
            for log in logs
            if log.resource_id in {project_id, *[w.id for w in workflows]} or log.action.startswith("project.") or log.action.startswith("files.")
        ],
    }


@router.get("/api/settings")
def settings_view(user: User = Depends(get_current_user)) -> dict:
    settings = get_settings()
    return {
        "app_name": settings.app_name,
        "llm_provider": settings.llm_provider if settings.live_llm_configured else "demo",
        "llm_model": settings.llm_model if settings.live_llm_configured else None,
        "live_llm_configured": settings.live_llm_configured,
        "demo_mode": not settings.live_llm_configured,
        "max_upload_mb": settings.max_upload_mb,
        "data_retention_days": settings.data_retention_days,
        "disclaimer": "CareModel AI is a healthcare data engineering prototype. It is not a certified clinical system and does not claim regulatory compliance.",
        "privacy_note": "Demo datasets are synthetic. Files are processed locally unless a live LLM provider is explicitly configured.",
    }
