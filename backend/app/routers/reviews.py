from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user, get_project_for_user
from app.models import HumanReviewDecision, HumanReviewRequest, User, WorkflowExecution
from app.routers.workflows import _resume_workflow
from app.schemas import ReviewDecisionIn
from app.services.audit import write_audit

router = APIRouter(tags=["reviews"])

CODE_BY_TITLE = {
    "Conflicting appointment frequency rules": "appointment_frequency",
    "Ambiguous doctor relationship on appointments": "doctor_appointment_link",
    "Uncertain meaning of status columns": "status_meaning",
    "Validation failed after automatic correction": "validation_escalation",
}


@router.get("/api/projects/{project_id}/reviews")
def list_reviews(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    get_project_for_user(db, user, project_id)
    latest = (
        db.query(WorkflowExecution)
        .filter(WorkflowExecution.project_id == project_id)
        .order_by(WorkflowExecution.created_at.desc())
        .first()
    )
    query = db.query(HumanReviewRequest).filter(HumanReviewRequest.project_id == project_id)
    if latest:
        query = query.filter(HumanReviewRequest.workflow_id == latest.id)
    rows = query.order_by(HumanReviewRequest.created_at.asc()).all()
    result = []
    for row in rows:
        decision = (
            db.query(HumanReviewDecision)
            .filter(HumanReviewDecision.request_id == row.id)
            .order_by(HumanReviewDecision.created_at.desc())
            .first()
        )
        result.append(
            {
                "id": row.id,
                "title": row.title,
                "question": row.question,
                "why_it_matters": row.why_it_matters,
                "options": row.options_json,
                "evidence": row.evidence,
                "consequences": row.consequences,
                "status": row.status,
                "decision": None
                if decision is None
                else {
                    "decision": decision.decision,
                    "selected_option": decision.selected_option,
                    "edited_value": decision.edited_value,
                    "clarification": decision.clarification,
                    "reason": decision.reason,
                },
            }
        )
    return result


@router.post("/api/reviews/{review_id}/decision")
def decide_review(
    review_id: str,
    payload: ReviewDecisionIn,
    background: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    review = db.get(HumanReviewRequest, review_id)
    if review is None:
        raise HTTPException(status_code=404, detail="Review request not found")
    project = get_project_for_user(db, user, review.project_id)
    decision = HumanReviewDecision(
        request_id=review.id,
        decision=payload.decision,
        selected_option=payload.selected_option,
        edited_value=payload.edited_value,
        clarification=payload.clarification,
        reason=payload.reason,
        decided_by=user.id,
    )
    db.add(decision)
    if payload.decision == "resuggest":
        review.status = "pending"
    else:
        review.status = "resolved"

    workflow = db.get(WorkflowExecution, review.workflow_id) if review.workflow_id else None
    if workflow:
        state = dict(workflow.state_json or {})
        decisions = dict(state.get("human_decisions") or {})
        code = CODE_BY_TITLE.get(review.title, review.title)
        chosen = payload.edited_value or payload.selected_option or payload.decision
        if payload.decision == "reject":
            chosen = "rejected"
        decisions[code] = chosen
        if payload.clarification:
            decisions[f"{code}_clarification"] = payload.clarification
        state["human_decisions"] = decisions
        workflow.state_json = state

    write_audit(
        db,
        action="review.decision",
        organization_id=project.organization_id,
        user_id=user.id,
        resource_type="review",
        resource_id=review.id,
        details={"decision": payload.decision, "reason": payload.reason, "selected_option": payload.selected_option},
    )
    db.commit()

    pending = (
        db.query(HumanReviewRequest)
        .filter(HumanReviewRequest.project_id == project.id, HumanReviewRequest.status == "pending")
        .count()
    )
    resumed = False
    if pending == 0 and workflow is not None:
        background.add_task(_resume_workflow, project.id, workflow.id)
        resumed = True
    return {"ok": True, "pending_reviews": pending, "workflow_resumed": resumed}
