from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = Field(min_length=1, max_length=255)
    organization_name: str = Field(min_length=1, max_length=255)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    organization_id: str | None = None
    organization_name: str | None = None
    demo_mode: bool = True
    live_llm_configured: bool = False

    model_config = {"from_attributes": True}


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str = ""
    business_request: str = ""


class ProjectUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    business_request: str | None = None
    status: str | None = None


class ProjectOut(BaseModel):
    id: str
    organization_id: str
    name: str
    description: str
    business_request: str
    status: str
    is_demo: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class FileOut(BaseModel):
    id: str
    project_id: str
    original_filename: str
    content_type: str
    extension: str
    size_bytes: int
    file_kind: str
    classification: str
    processing_status: str
    warnings: Any = None
    extracted_preview: str = ""
    created_at: datetime


class DatasetOut(BaseModel):
    id: str
    project_id: str
    file_id: str
    name: str
    row_count: int
    column_count: int
    quality_score: float | None
    profile_json: dict | None = None

    model_config = {"from_attributes": True}


class ReviewDecisionIn(BaseModel):
    decision: str = Field(pattern="^(approve|reject|edit|clarify|resuggest)$")
    selected_option: str = ""
    edited_value: str = ""
    clarification: str = ""
    reason: str = ""


class ModelPatch(BaseModel):
    name: str | None = None
    status: str | None = None
    model_json: dict | None = None


class DashboardOut(BaseModel):
    total_projects: int
    active_projects: int
    completed_workflows: int
    pending_reviews: int
    generated_models: int
    validation_success_rate: float | None
    recent_projects: list[dict]
    recent_agent_activity: list[dict]
    data_quality_overview: dict
    demo_mode: bool
    live_llm_configured: bool
