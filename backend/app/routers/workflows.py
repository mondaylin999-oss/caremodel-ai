from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from agents.orchestrator import WorkflowOrchestrator
from app.db import SessionLocal, get_db
from app.deps import get_current_user, get_project_for_user
from app.models import AgentRun, Project, User, WorkflowExecution
from app.services.audit import write_audit

router = APIRouter(tags=["workflows"])


def _run_workflow(project_id: str, workflow_id: str) -> None:
    db = SessionLocal()
    try:
        project = db.get(Project, project_id)
        workflow = db.get(WorkflowExecution, workflow_id)
        if project and workflow:
            WorkflowOrchestrator(db).start(project, workflow)
    finally:
        db.close()


def _resume_workflow(project_id: str, workflow_id: str) -> None:
    db = SessionLocal()
    try:
        project = db.get(Project, project_id)
        workflow = db.get(WorkflowExecution, workflow_id)
        if project and workflow:
            WorkflowOrchestrator(db).resume(project, workflow)
    finally:
        db.close()


@router.post("/api/projects/{project_id}/workflow/start")
def start_workflow(
    project_id: str,
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    project = get_project_for_user(db, user, project_id)
    workflow = WorkflowExecution(project_id=project.id, status="waiting", current_step="intake", state_json={})
    db.add(workflow)
    project.status = "running"
    write_audit(db, action="workflow.start", organization_id=project.organization_id, user_id=user.id, resource_type="project", resource_id=project.id)
    db.commit()
    db.refresh(workflow)
    background.add_task(_run_workflow, project.id, workflow.id)
    return {"workflow_id": workflow.id, "status": workflow.status}


@router.post("/api/projects/{project_id}/workflow/start-sync")
def start_workflow_sync(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    project = get_project_for_user(db, user, project_id)
    workflow = WorkflowExecution(project_id=project.id, status="waiting", current_step="intake", state_json={})
    db.add(workflow)
    db.commit()
    db.refresh(workflow)
    WorkflowOrchestrator(db).start(project, workflow)
    db.refresh(workflow)
    return {"workflow_id": workflow.id, "status": workflow.status, "current_step": workflow.current_step}


@router.get("/api/projects/{project_id}/workflow")
def get_workflow(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    get_project_for_user(db, user, project_id)
    workflow = (
        db.query(WorkflowExecution)
        .filter(WorkflowExecution.project_id == project_id)
        .order_by(WorkflowExecution.created_at.desc())
        .first()
    )
    if workflow is None:
        return {"workflow": None}
    runs = db.query(AgentRun).filter(AgentRun.workflow_id == workflow.id).order_by(AgentRun.started_at.asc()).all()
    latest_by_agent: dict[str, AgentRun] = {}
    for run in runs:
        latest_by_agent[run.agent_name] = run
    return {
        "workflow": {
            "id": workflow.id,
            "status": workflow.status,
            "current_step": workflow.current_step,
            "error_message": workflow.error_message,
            "retry_count": workflow.retry_count,
            "correction_cycles": workflow.correction_cycles,
            "demo_mode": workflow.demo_mode,
            "state": workflow.state_json,
            "created_at": workflow.created_at,
            "updated_at": workflow.updated_at,
        },
        "agents": [
            {
                "id": run.id,
                "agent_name": run.agent_name,
                "status": run.status,
                "attempt": run.attempt,
                "summary": (run.output_json or {}).get("summary"),
                "source": (run.output_json or {}).get("source"),
                "started_at": run.started_at,
                "finished_at": run.finished_at,
            }
            for run in latest_by_agent.values()
        ],
        "history": [
            {
                "id": run.id,
                "agent_name": run.agent_name,
                "status": run.status,
                "attempt": run.attempt,
                "started_at": run.started_at,
                "finished_at": run.finished_at,
            }
            for run in runs
        ],
    }


@router.get("/api/workflows/{workflow_id}/agents")
def workflow_agents(workflow_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    workflow = db.get(WorkflowExecution, workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail="Workflow not found")
    get_project_for_user(db, user, workflow.project_id)
    runs = db.query(AgentRun).filter(AgentRun.workflow_id == workflow_id).order_by(AgentRun.started_at.asc()).all()
    return [
        {
            "id": run.id,
            "agent_name": run.agent_name,
            "status": run.status,
            "attempt": run.attempt,
            "output": run.output_json,
            "error_message": run.error_message,
        }
        for run in runs
    ]


@router.get("/api/agents/{agent_id}/output")
def agent_output(agent_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    run = db.get(AgentRun, agent_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Agent run not found")
    workflow = db.get(WorkflowExecution, run.workflow_id)
    get_project_for_user(db, user, workflow.project_id)
    return {"id": run.id, "agent_name": run.agent_name, "status": run.status, "output": run.output_json, "error_message": run.error_message}


@router.post("/api/projects/{project_id}/workflow/resume")
def resume_workflow(
    project_id: str,
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    project = get_project_for_user(db, user, project_id)
    workflow = (
        db.query(WorkflowExecution)
        .filter(WorkflowExecution.project_id == project_id)
        .order_by(WorkflowExecution.created_at.desc())
        .first()
    )
    if workflow is None:
        raise HTTPException(status_code=404, detail="No workflow to resume")
    background.add_task(_resume_workflow, project.id, workflow.id)
    return {"workflow_id": workflow.id, "status": "running"}
