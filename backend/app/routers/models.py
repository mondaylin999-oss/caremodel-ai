from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from agents.validation import ValidationAgent
from app.db import get_db
from app.deps import get_current_user, get_project_for_user
from app.models import DataModel, GeneratedReport, GeneratedSchema, User, ValidationRun
from app.schemas import ModelPatch
from app.services.sql_safety import validate_sql

router = APIRouter(tags=["models"])


def _latest_model(db: Session, project_id: str) -> DataModel | None:
    return db.query(DataModel).filter(DataModel.project_id == project_id).order_by(DataModel.created_at.desc()).first()


@router.get("/api/projects/{project_id}/models")
def list_models(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    get_project_for_user(db, user, project_id)
    models = db.query(DataModel).filter(DataModel.project_id == project_id).order_by(DataModel.created_at.desc()).all()
    return [
        {
            "id": m.id,
            "name": m.name,
            "version": m.version,
            "status": m.status,
            "created_at": m.created_at,
        }
        for m in models
    ]


@router.get("/api/models/{model_id}")
def get_model(model_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    model = db.get(DataModel, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    get_project_for_user(db, user, model.project_id)
    schema = db.query(GeneratedSchema).filter(GeneratedSchema.model_id == model.id).order_by(GeneratedSchema.created_at.desc()).first()
    return {
        "id": model.id,
        "project_id": model.project_id,
        "name": model.name,
        "version": model.version,
        "status": model.status,
        "model_json": model.model_json,
        "mermaid": model.mermaid,
        "sqlalchemy_code": model.sqlalchemy_code,
        "data_dictionary": model.data_dictionary,
        "sql": schema.sql_text if schema else "",
        "alembic_script": schema.alembic_script if schema else "",
    }


@router.patch("/api/models/{model_id}")
def patch_model(model_id: str, payload: ModelPatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    model = db.get(DataModel, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    get_project_for_user(db, user, model.project_id)
    if payload.name is not None:
        model.name = payload.name
    if payload.status is not None:
        model.status = payload.status
    if payload.model_json is not None:
        model.model_json = payload.model_json
    db.commit()
    return {"id": model.id, "status": model.status, "name": model.name}


@router.post("/api/projects/{project_id}/models/generate")
def generate_model_placeholder(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    get_project_for_user(db, user, project_id)
    model = _latest_model(db, project_id)
    if model is None:
        raise HTTPException(status_code=409, detail="Start the workflow to generate a model from project evidence.")
    return {"id": model.id, "status": model.status}


@router.post("/api/models/{model_id}/validate")
def validate_model(model_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    model = db.get(DataModel, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    get_project_for_user(db, user, model.project_id)
    schema = db.query(GeneratedSchema).filter(GeneratedSchema.model_id == model.id).first()
    result = ValidationAgent().run({"model": {"model": model.model_json, "sql": schema.sql_text if schema else ""}})
    run = ValidationRun(model_id=model.id, status=result.status, passed=bool(result.output.get("passed")), summary=result.output)
    db.add(run)
    db.commit()
    return result.output


@router.get("/api/models/{model_id}/validation")
def get_validation(model_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    model = db.get(DataModel, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    get_project_for_user(db, user, model.project_id)
    run = db.query(ValidationRun).filter(ValidationRun.model_id == model.id).order_by(ValidationRun.created_at.desc()).first()
    if run is None:
        return {"validation": None}
    return {"id": run.id, "passed": run.passed, "status": run.status, "summary": run.summary, "created_at": run.created_at}


@router.get("/api/models/{model_id}/export/sql")
def export_sql(model_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> PlainTextResponse:
    model = db.get(DataModel, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    get_project_for_user(db, user, model.project_id)
    schema = db.query(GeneratedSchema).filter(GeneratedSchema.model_id == model.id).first()
    sql = schema.sql_text if schema else ""
    check = validate_sql(sql)
    header = "-- Preview only. Review before execution.\n"
    if not check["ok"]:
        header += "-- WARNING: SQL safety check reported issues.\n"
    return PlainTextResponse(header + sql)


@router.get("/api/models/{model_id}/export/json")
def export_json(model_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    model = db.get(DataModel, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    get_project_for_user(db, user, model.project_id)
    return {"model": model.model_json, "data_dictionary": model.data_dictionary, "mermaid": model.mermaid}


@router.get("/api/models/{model_id}/export/diagram")
def export_diagram(model_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    model = db.get(DataModel, model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    get_project_for_user(db, user, model.project_id)
    return {"format": "mermaid", "diagram": model.mermaid, "model": model.model_json}


@router.get("/api/projects/{project_id}/report")
def project_report(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    get_project_for_user(db, user, project_id)
    report = (
        db.query(GeneratedReport)
        .filter(GeneratedReport.project_id == project_id)
        .order_by(GeneratedReport.created_at.desc())
        .first()
    )
    if report is None:
        return {"report": None, "note": "The engineering report is produced after human review and workflow completion."}
    return {"id": report.id, "report_type": report.report_type, "content": report.content, "created_at": report.created_at}


@router.get("/api/projects/{project_id}/requirements")
def get_requirements(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    from app.models import IdentifiedEntity, IdentifiedRelationship, Requirement

    get_project_for_user(db, user, project_id)
    return {
        "requirements": [
            {
                "id": r.id,
                "category": r.category,
                "text": r.text,
                "source": r.source,
                "confidence": r.confidence,
                "is_assumption": r.is_assumption,
            }
            for r in db.query(Requirement).filter(Requirement.project_id == project_id).all()
        ],
        "entities": [
            {"id": e.id, "name": e.name, "description": e.description, "confidence": e.confidence}
            for e in db.query(IdentifiedEntity).filter(IdentifiedEntity.project_id == project_id).all()
        ],
        "relationships": [
            {
                "id": r.id,
                "from_entity": r.from_entity,
                "to_entity": r.to_entity,
                "cardinality": r.cardinality,
                "uncertain": r.uncertain,
                "evidence": r.evidence,
            }
            for r in db.query(IdentifiedRelationship).filter(IdentifiedRelationship.project_id == project_id).all()
        ],
    }


@router.post("/api/projects/{project_id}/requirements/analyze")
def analyze_requirements(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    get_project_for_user(db, user, project_id)
    return get_requirements(project_id, user, db)
