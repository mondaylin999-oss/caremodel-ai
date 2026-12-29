from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_user, get_project_for_user
from app.models import Dataset, DatasetQualityIssue, ProjectFile, User
from app.schemas import DatasetOut
from app.services.ingestion import load_dataframe
from app.services.profiling import profile_dataframe

router = APIRouter(tags=["datasets"])


@router.get("/api/projects/{project_id}/datasets", response_model=list[DatasetOut])
def list_datasets(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[Dataset]:
    get_project_for_user(db, user, project_id)
    return db.query(Dataset).filter(Dataset.project_id == project_id).all()


@router.get("/api/datasets/{dataset_id}/preview")
def preview_dataset(dataset_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    get_project_for_user(db, user, dataset.project_id)
    file_row = db.get(ProjectFile, dataset.file_id)
    if file_row is None:
        raise HTTPException(status_code=404, detail="Source file not found")
    df = load_dataframe(Path(file_row.storage_path), file_row.extension)
    preview = df.head(25).fillna("").astype(str)
    return {
        "dataset_id": dataset.id,
        "name": dataset.name,
        "columns": list(preview.columns),
        "rows": preview.to_dict(orient="records"),
        "row_count": int(len(df)),
        "note": "Preview shows a limited sample. Original uploaded data is not modified.",
    }


@router.post("/api/datasets/{dataset_id}/profile")
def profile_dataset(dataset_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found")
    get_project_for_user(db, user, dataset.project_id)
    file_row = db.get(ProjectFile, dataset.file_id)
    df = load_dataframe(Path(file_row.storage_path), file_row.extension)
    profile = profile_dataframe(df, dataset.name)
    dataset.profile_json = profile
    dataset.quality_score = profile["quality_score"]
    dataset.row_count = profile["row_count"]
    dataset.column_count = profile["column_count"]
    db.commit()
    return profile


@router.get("/api/projects/{project_id}/quality")
def project_quality(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    get_project_for_user(db, user, project_id)
    datasets = db.query(Dataset).filter(Dataset.project_id == project_id).all()
    issues = []
    for dataset in datasets:
        for issue in db.query(DatasetQualityIssue).filter(DatasetQualityIssue.dataset_id == dataset.id).all():
            issues.append(
                {
                    "id": issue.id,
                    "dataset_id": dataset.id,
                    "dataset_name": "cross-dataset" if issue.issue_type == "inconsistent_department_names" else dataset.name,
                    "issue_type": issue.issue_type,
                    "severity": issue.severity,
                    "column_name": issue.column_name,
                    "description": issue.description,
                    "suggested_correction": issue.suggested_correction,
                    "row_refs": issue.row_refs,
                }
            )
    scores = [d.quality_score for d in datasets if d.quality_score is not None]
    return {
        "datasets": [
            {
                "id": d.id,
                "name": d.name,
                "row_count": d.row_count,
                "column_count": d.column_count,
                "quality_score": d.quality_score,
                "profile": d.profile_json,
            }
            for d in datasets
        ],
        "issues": issues,
        "average_quality_score": round(sum(scores) / len(scores), 2) if scores else None,
        "note": "Suggested corrections are not applied automatically. Original files remain unchanged.",
    }
