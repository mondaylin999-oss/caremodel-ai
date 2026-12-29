from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.deps import get_current_user, get_project_for_user
from app.models import ProjectFile, User
from app.schemas import FileOut
from app.services.audit import write_audit
from app.services.ingestion import ALLOWED_EXTENSIONS, classify_file, extract_text

router = APIRouter(tags=["files"])


def _file_out(item: ProjectFile) -> FileOut:
    return FileOut(
        id=item.id,
        project_id=item.project_id,
        original_filename=item.original_filename,
        content_type=item.content_type,
        extension=item.extension,
        size_bytes=item.size_bytes,
        file_kind=item.file_kind,
        classification=item.classification,
        processing_status=item.processing_status,
        warnings=item.warnings,
        extracted_preview=(item.extracted_text or "")[:1500],
        created_at=item.created_at,
    )


@router.post("/api/projects/{project_id}/files", response_model=list[FileOut])
async def upload_files(
    project_id: str,
    files: list[UploadFile] = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FileOut]:
    project = get_project_for_user(db, user, project_id)
    settings = get_settings()
    saved: list[ProjectFile] = []
    dest_dir = Path(settings.upload_dir) / project.organization_id / project.id
    dest_dir.mkdir(parents=True, exist_ok=True)

    for upload in files:
        filename = Path(upload.filename or "upload.bin").name
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")
        content = await upload.read()
        if len(content) > settings.max_upload_bytes:
            raise HTTPException(status_code=400, detail=f"{filename} exceeds the {settings.max_upload_mb} MB limit")
        stored = f"{uuid4().hex}{ext}"
        path = dest_dir / stored
        path.write_bytes(content)
        kind, classification = classify_file(filename)
        text, warnings = extract_text(path, ext)
        row = ProjectFile(
            project_id=project.id,
            original_filename=filename,
            stored_filename=stored,
            content_type=upload.content_type or "application/octet-stream",
            extension=ext,
            size_bytes=len(content),
            storage_path=str(path),
            file_kind=kind,
            classification=classification,
            extracted_text=text[:20000],
            processing_status="processed" if text or kind == "dataset" else "unreadable",
            warnings=warnings,
        )
        db.add(row)
        saved.append(row)
    write_audit(
        db,
        action="files.upload",
        organization_id=project.organization_id,
        user_id=user.id,
        resource_type="project",
        resource_id=project.id,
        details={"count": len(saved), "filenames": [f.original_filename for f in saved]},
    )
    db.commit()
    for row in saved:
        db.refresh(row)
    return [_file_out(row) for row in saved]


@router.get("/api/projects/{project_id}/files", response_model=list[FileOut])
def list_files(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[FileOut]:
    get_project_for_user(db, user, project_id)
    rows = db.query(ProjectFile).filter(ProjectFile.project_id == project_id).order_by(ProjectFile.created_at.asc()).all()
    return [_file_out(row) for row in rows]


@router.get("/api/files/{file_id}", response_model=FileOut)
def get_file(file_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> FileOut:
    row = db.get(ProjectFile, file_id)
    if row is None:
        raise HTTPException(status_code=404, detail="File not found")
    get_project_for_user(db, user, row.project_id)
    return _file_out(row)
