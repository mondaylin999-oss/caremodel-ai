from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user, get_project_for_user, user_org_ids
from app.models import Project, User
from app.schemas import ProjectCreate, ProjectOut, ProjectUpdate
from app.services.audit import write_audit

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("", response_model=list[ProjectOut])
def list_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[Project]:
    org_ids = user_org_ids(db, user)
    if not org_ids:
        return []
    return db.query(Project).filter(Project.organization_id.in_(org_ids)).order_by(Project.updated_at.desc()).all()


@router.post("", response_model=ProjectOut)
def create_project(payload: ProjectCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Project:
    org_ids = user_org_ids(db, user)
    if not org_ids:
        raise HTTPException(status_code=400, detail="User has no organization")
    project = Project(
        organization_id=org_ids[0],
        name=payload.name,
        description=payload.description,
        business_request=payload.business_request,
        created_by=user.id,
        status="draft",
    )
    db.add(project)
    db.flush()
    write_audit(db, action="project.create", organization_id=org_ids[0], user_id=user.id, resource_type="project", resource_id=project.id)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Project:
    return get_project_for_user(db, user, project_id)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: str,
    payload: ProjectUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    project = get_project_for_user(db, user, project_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    project.updated_at = datetime.now(timezone.utc)
    write_audit(db, action="project.update", organization_id=project.organization_id, user_id=user.id, resource_type="project", resource_id=project.id)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}")
def delete_project(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    project = get_project_for_user(db, user, project_id)
    write_audit(db, action="project.delete", organization_id=project.organization_id, user_id=user.id, resource_type="project", resource_id=project.id)
    db.delete(project)
    db.commit()
    return {"ok": True}
