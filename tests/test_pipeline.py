from pathlib import Path

from agents.requirement_analyst import RequirementAnalystAgent
from agents.schemas import RequirementAnalysis

ROOT = Path(__file__).resolve().parents[1]


def test_requirement_schema_and_contradiction():
    text = (ROOT / "sample_documents" / "carebridge_requirements.txt").read_text(encoding="utf-8")
    result = RequirementAnalystAgent().run({"intake": {"extracted_text": {"f1": text}, "file_inventory": [{"file_id": "f1", "filename": "carebridge_requirements.txt", "file_kind": "document", "classification": "business_requirements"}]}, "business_request": ""})
    parsed = RequirementAnalysis.model_validate(result.output)
    assert parsed.requirements
    assert "Patient" in parsed.entities
    assert parsed.contradictions


def test_upload_profile_workflow_review_resume(client, auth_header):
    projects = client.get("/api/projects", headers=auth_header).json()
    project_id = next(p["id"] for p in projects if p["is_demo"])

    files = {
        "files": ("extra_notes.txt", b"Patients can book multiple appointments with doctors.", "text/plain")
    }
    upload = client.post(f"/api/projects/{project_id}/files", headers=auth_header, files=files)
    assert upload.status_code == 200, upload.text

    listed = client.get(f"/api/projects/{project_id}/files", headers=auth_header)
    assert listed.status_code == 200
    assert any(item["original_filename"] == "extra_notes.txt" for item in listed.json())

    started = client.post(f"/api/projects/{project_id}/workflow/start-sync", headers=auth_header)
    assert started.status_code == 200, started.text
    assert started.json()["status"] == "requires_human_review"

    workflow = client.get(f"/api/projects/{project_id}/workflow", headers=auth_header).json()
    assert workflow["workflow"]["status"] == "requires_human_review"
    assert workflow["agents"]

    datasets = client.get(f"/api/projects/{project_id}/datasets", headers=auth_header).json()
    assert datasets
    preview = client.get(f"/api/datasets/{datasets[0]['id']}/preview", headers=auth_header)
    assert preview.status_code == 200
    assert preview.json()["rows"]

    quality = client.get(f"/api/projects/{project_id}/quality", headers=auth_header).json()
    assert quality["issues"]

    models = client.get(f"/api/projects/{project_id}/models", headers=auth_header).json()
    assert models
    model_id = models[0]["id"]
    model = client.get(f"/api/models/{model_id}", headers=auth_header).json()
    assert model["sql"]
    assert model["mermaid"]

    validation = client.get(f"/api/models/{model_id}/validation", headers=auth_header).json()
    assert validation["summary"]["label"].startswith("Validation results are deterministic")

    reviews = client.get(f"/api/projects/{project_id}/reviews", headers=auth_header).json()
    pending = [r for r in reviews if r["status"] == "pending"]
    assert pending
    for review in pending:
        option = (review["options"] or [{"id": "approve"}])[0]["id"]
        decision = client.post(
            f"/api/reviews/{review['id']}/decision",
            headers=auth_header,
            json={"decision": "approve", "selected_option": option, "reason": "Approved in automated test"},
        )
        assert decision.status_code == 200, decision.text

    # Resume synchronously through the orchestrator path used by the API background task.
    from app.db import SessionLocal
    from app.models import Project, WorkflowExecution
    from agents.orchestrator import WorkflowOrchestrator

    db = SessionLocal()
    try:
        project = db.get(Project, project_id)
        wf = db.query(WorkflowExecution).filter(WorkflowExecution.project_id == project_id).order_by(WorkflowExecution.created_at.desc()).first()
        WorkflowOrchestrator(db).resume(project, wf)
        db.refresh(wf)
        assert wf.status == "completed"
    finally:
        db.close()

    report = client.get(f"/api/projects/{project_id}/report", headers=auth_header).json()
    assert report["content"]["verified_results"]["validation"]["passed"] is True

    history = client.get(f"/api/projects/{project_id}/history", headers=auth_header).json()
    assert history["audit_logs"]

    dashboard = client.get("/api/dashboard", headers=auth_header).json()
    assert dashboard["total_projects"] >= 1
    assert dashboard["generated_models"] >= 1
