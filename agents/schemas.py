from typing import Any, Literal

from pydantic import BaseModel, Field


class AgentResult(BaseModel):
    agent_name: str
    status: Literal["completed", "failed", "requires_human_review", "skipped"]
    summary: str
    output: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    source: Literal["deterministic", "demo_deterministic", "live_llm", "hybrid"] = "deterministic"
    requires_human_review: bool = False


class RequirementItem(BaseModel):
    category: str
    text: str
    source: str
    confidence: float
    is_assumption: bool = False


class RequirementAnalysis(BaseModel):
    requirements: list[RequirementItem]
    entities: list[str]
    relationships: list[dict[str, Any]]
    business_rules: list[str]
    contradictions: list[dict[str, Any]]
    missing_information: list[str]
    assumptions: list[str]
    source: str


class TerminologyMapping(BaseModel):
    mappings: list[dict[str, Any]]
    ambiguous_fields: list[dict[str, Any]]
    notes: list[str]
    standards_claimed: bool = False
    source: str


class ModelAttributeSpec(BaseModel):
    name: str
    data_type: str
    is_primary_key: bool = False
    is_foreign_key: bool = False
    nullable: bool = True
    constraints: list[str] = Field(default_factory=list)
    source_evidence: list[str] = Field(default_factory=list)
    uncertainty: str = "supported"


class ModelEntitySpec(BaseModel):
    name: str
    description: str
    attributes: list[ModelAttributeSpec]
    source_evidence: list[str] = Field(default_factory=list)
    confidence: float = 0.7


class ModelRelationshipSpec(BaseModel):
    from_entity: str
    to_entity: str
    from_attribute: str = ""
    to_attribute: str = ""
    cardinality: str = "one-to-many"
    uncertain: bool = False
    evidence: list[str] = Field(default_factory=list)


class GeneratedModelSpec(BaseModel):
    name: str
    entities: list[ModelEntitySpec]
    relationships: list[ModelRelationshipSpec]
    decisions: list[str]
    assumptions: list[str]
    source: str
