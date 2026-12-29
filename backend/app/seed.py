from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd
from sqlalchemy.orm import Session

from app.config import ROOT_DIR, get_settings
from app.models import Organization, OrganizationMember, Project, ProjectFile, User
from app.security import hash_password
from app.services.ingestion import classify_file

SAMPLE_DATA = ROOT_DIR / "sample_data"
SAMPLE_DOCS = ROOT_DIR / "sample_documents"


def ensure_sample_artifacts() -> None:
    SAMPLE_DATA.mkdir(parents=True, exist_ok=True)
    SAMPLE_DOCS.mkdir(parents=True, exist_ok=True)

    doctors_csv = SAMPLE_DATA / "doctors.csv"
    doctors_xlsx = SAMPLE_DATA / "doctors.xlsx"
    if doctors_csv.exists():
        pd.read_csv(doctors_csv).to_excel(doctors_xlsx, index=False)

    req_txt = SAMPLE_DOCS / "carebridge_requirements.txt"
    req_docx = SAMPLE_DOCS / "carebridge_requirements.docx"
    req_pdf = SAMPLE_DOCS / "carebridge_requirements.pdf"
    text = req_txt.read_text(encoding="utf-8") if req_txt.exists() else "CareBridge requirements"

    if not req_docx.exists():
        from docx import Document

        doc = Document()
        for line in text.splitlines():
            doc.add_paragraph(line)
        doc.save(req_docx)

    if not req_pdf.exists():
        import fitz

        pdf = fitz.open()
        page = pdf.new_page()
        page.insert_textbox(fitz.Rect(40, 40, 555, 800), text, fontsize=10)
        pdf.save(req_pdf)
        pdf.close()


def seed_demo(db: Session) -> dict:
    ensure_sample_artifacts()
    settings = get_settings()
    user = db.query(User).filter(User.email == settings.demo_email).one_or_none()
    if user is None:
        user = User(
            email=settings.demo_email,
            hashed_password=hash_password(settings.demo_password),
            full_name="CareBridge Demo Analyst",
        )
        db.add(user)
        db.flush()

    org = db.query(Organization).filter(Organization.slug == "carebridge-medical-center").one_or_none()
    if org is None:
        org = Organization(name="CareBridge Medical Center", slug="carebridge-medical-center")
        db.add(org)
        db.flush()

    membership = (
        db.query(OrganizationMember)
        .filter(OrganizationMember.organization_id == org.id, OrganizationMember.user_id == user.id)
        .one_or_none()
    )
    if membership is None:
        db.add(OrganizationMember(organization_id=org.id, user_id=user.id, role="owner"))

    project = (
        db.query(Project)
        .filter(Project.organization_id == org.id, Project.is_demo.is_(True))
        .one_or_none()
    )
    if project is None:
        project = Project(
            organization_id=org.id,
            name="CareBridge HIS Modernization",
            description="Synthetic demonstration workspace for CareBridge Medical Center.",
            business_request=(
                "Design a healthcare information database for our medical center. We need to manage "
                "patients, doctors, departments, appointments, services, billing, and payments. "
                "Identify problems in the existing data and generate a validated PostgreSQL database model."
            ),
            status="ready",
            is_demo=True,
            created_by=user.id,
        )
        db.add(project)
        db.flush()

    upload_root = Path(settings.upload_dir) / org.id / project.id
    upload_root.mkdir(parents=True, exist_ok=True)

    demo_files = [
        SAMPLE_DOCS / "carebridge_requirements.docx",
        SAMPLE_DOCS / "carebridge_requirements.pdf",
        SAMPLE_DOCS / "carebridge_data_dictionary.txt",
        SAMPLE_DATA / "patients.csv",
        SAMPLE_DATA / "doctors.xlsx",
        SAMPLE_DATA / "departments.csv",
        SAMPLE_DATA / "appointments.csv",
        SAMPLE_DATA / "billing.csv",
        SAMPLE_DATA / "services.csv",
    ]
    existing = {f.original_filename for f in db.query(ProjectFile).filter(ProjectFile.project_id == project.id).all()}
    for src in demo_files:
        if not src.exists() or src.name in existing:
            continue
        dest = upload_root / src.name
        shutil.copy2(src, dest)
        kind, classification = classify_file(src.name)
        db.add(
            ProjectFile(
                project_id=project.id,
                original_filename=src.name,
                stored_filename=src.name,
                content_type="application/octet-stream",
                extension=src.suffix.lower(),
                size_bytes=dest.stat().st_size,
                storage_path=str(dest),
                file_kind=kind,
                classification=classification,
                processing_status="uploaded",
            )
        )
    db.commit()
    return {"user_id": user.id, "organization_id": org.id, "project_id": project.id}
