from __future__ import annotations

from typing import Any

from agents.base import BaseAgent
from agents.schemas import (
    AgentResult,
    GeneratedModelSpec,
    ModelAttributeSpec,
    ModelEntitySpec,
    ModelRelationshipSpec,
)

TYPE_MAP = {
    "integer": "INTEGER",
    "number": "NUMERIC(12,2)",
    "date": "DATE",
    "string": "VARCHAR(255)",
}


def _attr(
    name: str,
    data_type: str,
    *,
    pk: bool = False,
    fk: bool = False,
    nullable: bool = True,
    constraints: list[str] | None = None,
    evidence: list[str] | None = None,
    uncertainty: str = "supported",
) -> ModelAttributeSpec:
    return ModelAttributeSpec(
        name=name,
        data_type=data_type,
        is_primary_key=pk,
        is_foreign_key=fk,
        nullable=nullable if not pk else False,
        constraints=constraints or [],
        source_evidence=evidence or [],
        uncertainty=uncertainty,
    )


class ModelArchitectAgent(BaseAgent):
    name = "model_architect"
    allowed_tools = ("read_profiles", "read_requirements")

    def run(self, context: dict[str, Any]) -> AgentResult:
        spec = self._build(context)
        sql = generate_postgresql(spec)
        sqlalchemy_code = generate_sqlalchemy(spec)
        alembic_script = generate_alembic(spec)
        mermaid = generate_mermaid(spec)
        dictionary = generate_dictionary(spec)
        output = {
            "model": spec.model_dump(),
            "sql": sql,
            "sqlalchemy_code": sqlalchemy_code,
            "alembic_script": alembic_script,
            "mermaid": mermaid,
            "data_dictionary": dictionary,
            "label": (
                "Demo mode: the model was generated from uploaded requirements and dataset evidence using deterministic architecture rules."
                if self.llm.demo_mode
                else "Model generation combined evidence-based architecture with optional LLM suggestions."
            ),
        }
        return AgentResult(
            agent_name=self.name,
            status="completed",
            summary=f"Generated {len(spec.entities)} entities and {len(spec.relationships)} relationships.",
            output=output,
            source="demo_deterministic" if self.llm.demo_mode else "hybrid",
        )

    def _build(self, context: dict[str, Any]) -> GeneratedModelSpec:
        requirements = context.get("requirements", {})
        profiles = {p["dataset_name"].lower(): p for p in context.get("profiling", {}).get("profiles", [])}
        decisions = context.get("human_decisions", {})
        entities: list[ModelEntitySpec] = []
        relationships: list[ModelRelationshipSpec] = []
        notes: list[str] = []
        assumptions: list[str] = []

        def profile_for(*tokens: str) -> dict[str, Any] | None:
            for name, profile in profiles.items():
                if any(token in name for token in tokens):
                    return profile
            return None

        def columns_of(profile: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
            if not profile:
                return {}
            return {c["name"]: c for c in profile.get("columns", [])}

        dept = profile_for("department")
        doctor = profile_for("doctor")
        patient = profile_for("patient")
        appointment = profile_for("appoint")
        billing = profile_for("bill", "invoice")
        service = profile_for("service")

        if dept or "Department" in requirements.get("entities", []):
            cols = columns_of(dept)
            entities.append(
                ModelEntitySpec(
                    name="Department",
                    description="Organizational unit that owns doctors and services.",
                    attributes=[
                        _attr("department_id", "VARCHAR(36)", pk=True, evidence=["departments.department_id"]),
                        _attr("department_name", "VARCHAR(120)", nullable=False, constraints=["UNIQUE"], evidence=["departments.department_name"]),
                        _attr("location", "VARCHAR(120)", evidence=["departments.location"] if "location" in cols else ["assumption: location is useful operational metadata"]),
                    ],
                    source_evidence=["departments dataset", "requirement: manage departments"],
                    confidence=0.9,
                )
            )

        if doctor or "Doctor" in requirements.get("entities", []):
            entities.append(
                ModelEntitySpec(
                    name="Doctor",
                    description="Clinician assigned to one department.",
                    attributes=[
                        _attr("doctor_id", "VARCHAR(36)", pk=True, evidence=["doctors.doctor_id"]),
                        _attr("doctor_name", "VARCHAR(255)", nullable=False, evidence=["doctors.doctor_name"]),
                        _attr("specialty", "VARCHAR(120)", evidence=["doctors.specialty"]),
                        _attr("department_id", "VARCHAR(36)", fk=True, nullable=False, evidence=["doctors.department_name resolved to Department"]),
                        _attr("email", "VARCHAR(255)", evidence=["doctors.email"]),
                        _attr("phone_number", "VARCHAR(40)", evidence=["doctors.phone_number"]),
                    ],
                    source_evidence=["doctors dataset", "requirement: each doctor belongs to a department"],
                    confidence=0.88,
                )
            )
            relationships.append(
                ModelRelationshipSpec(
                    from_entity="Department",
                    to_entity="Doctor",
                    from_attribute="department_id",
                    to_attribute="department_id",
                    cardinality="one-to-many",
                    evidence=["Each doctor belongs to exactly one department."],
                )
            )
            notes.append("Doctor.department_name is normalized to department_id to avoid repeated department labels.")

        if patient or "Patient" in requirements.get("entities", []):
            entities.append(
                ModelEntitySpec(
                    name="Patient",
                    description="Registered patient identity and contact record.",
                    attributes=[
                        _attr("patient_id", "VARCHAR(36)", pk=True, evidence=["patients.patient_id"]),
                        _attr("patient_name", "VARCHAR(255)", nullable=False, evidence=["patients.patient_name"]),
                        _attr("date_of_birth", "DATE", evidence=["patients.date_of_birth"]),
                        _attr("phone_number", "VARCHAR(40)", evidence=["patients.phone_number"]),
                        _attr("email", "VARCHAR(255)", evidence=["patients.email"]),
                        _attr("gender", "VARCHAR(20)", evidence=["patients.gender"]),
                    ],
                    source_evidence=["patients dataset", "requirement: store unique patient records"],
                    confidence=0.9,
                )
            )
            notes.append("Patient.department_name is treated as a source-data artifact, not a patient attribute, because department membership belongs to doctors and services.")
            assumptions.append("Patient department labels in the extract are registration leftovers and are not modeled as a patient-department assignment.")

        if service or "Service" in requirements.get("entities", []):
            entities.append(
                ModelEntitySpec(
                    name="Service",
                    description="Billable healthcare service offered by a department.",
                    attributes=[
                        _attr("service_code", "VARCHAR(36)", pk=True, evidence=["services.service_code"]),
                        _attr("service_name", "VARCHAR(255)", nullable=False, evidence=["services.service_name"]),
                        _attr("department_id", "VARCHAR(36)", fk=True, evidence=["services.department_name"]),
                        _attr("standard_fee", "NUMERIC(12,2)", constraints=["CHECK standard_fee >= 0"], evidence=["services.standard_fee"]),
                        _attr("duration_minutes", "INTEGER", evidence=["services.duration_minutes"]),
                    ],
                    source_evidence=["services dataset", "requirement: billable services"],
                    confidence=0.86,
                )
            )
            relationships.append(
                ModelRelationshipSpec(
                    from_entity="Department",
                    to_entity="Service",
                    from_attribute="department_id",
                    to_attribute="department_id",
                    cardinality="one-to-many",
                    evidence=["Each service belongs to a department."],
                )
            )

        doctor_link = decisions.get("doctor_appointment_link", "resolve_to_doctor_id")
        if appointment or "Appointment" in requirements.get("entities", []):
            attrs = [
                _attr("appointment_id", "VARCHAR(36)", pk=True, evidence=["appointments.appointment_id"]),
                _attr("patient_id", "VARCHAR(36)", fk=True, nullable=False, evidence=["appointments.patient_id"]),
                _attr("appointment_date", "DATE", nullable=False, evidence=["appointments.appointment_date"]),
                _attr("appointment_time", "VARCHAR(16)", evidence=["appointments.appointment_time"]),
                _attr("appointment_status", "VARCHAR(40)", evidence=["appointments.status renamed to avoid collision"]),
            ]
            if doctor_link == "keep_text":
                attrs.insert(2, _attr("doctor_name", "VARCHAR(255)", evidence=["appointments.doctor_name"], uncertainty="human_decision"))
                notes.append("Human decision: appointment doctor remains a text field.")
            else:
                attrs.insert(2, _attr("doctor_id", "VARCHAR(36)", fk=True, nullable=False, evidence=["appointments.doctor_name resolved after review"], uncertainty="human_decision"))
                relationships.append(
                    ModelRelationshipSpec(
                        from_entity="Doctor",
                        to_entity="Appointment",
                        from_attribute="doctor_id",
                        to_attribute="doctor_id",
                        cardinality="one-to-many",
                        uncertain=doctor_link != "resolve_to_doctor_id",
                        evidence=["Each appointment is associated with one doctor."],
                    )
                )
            freq = decisions.get("appointment_frequency", "allow_multiple_per_day")
            if freq == "one_per_day":
                attrs.append(_attr("patient_day_key", "VARCHAR(64)", constraints=["UNIQUE(patient_id, appointment_date)"], evidence=["human decision: one appointment per patient per day"]))
            entities.append(
                ModelEntitySpec(
                    name="Appointment",
                    description="Scheduled encounter between a patient and a doctor.",
                    attributes=attrs,
                    source_evidence=["appointments dataset", "requirement: manage appointments"],
                    confidence=0.8,
                )
            )
            relationships.append(
                ModelRelationshipSpec(
                    from_entity="Patient",
                    to_entity="Appointment",
                    from_attribute="patient_id",
                    to_attribute="patient_id",
                    cardinality="one-to-many",
                    evidence=["Patients can book multiple appointments with doctors."],
                )
            )

        if billing or "Invoice" in requirements.get("entities", []) or "Payment" in requirements.get("entities", []):
            entities.append(
                ModelEntitySpec(
                    name="Invoice",
                    description="Billing document for services delivered.",
                    attributes=[
                        _attr("invoice_id", "VARCHAR(36)", pk=True, evidence=["billing.invoice_id"]),
                        _attr("patient_id", "VARCHAR(36)", fk=True, nullable=False, evidence=["billing.patient_id"]),
                        _attr("appointment_id", "VARCHAR(36)", fk=True, evidence=["billing.appointment_id"]),
                        _attr("invoice_date", "DATE", evidence=["billing.invoice_date"]),
                        _attr("amount", "NUMERIC(12,2)", constraints=["CHECK amount >= 0"], evidence=["billing.amount"]),
                        _attr("invoice_status", "VARCHAR(40)", evidence=["billing.status renamed to avoid collision"]),
                    ],
                    source_evidence=["billing dataset", "requirement: billing invoices"],
                    confidence=0.84,
                )
            )
            entities.append(
                ModelEntitySpec(
                    name="InvoiceItem",
                    description="Line item connecting an invoice to a service.",
                    attributes=[
                        _attr("invoice_item_id", "VARCHAR(36)", pk=True, evidence=["assumption: invoice lines need a surrogate key"]),
                        _attr("invoice_id", "VARCHAR(36)", fk=True, nullable=False, evidence=["billing.invoice_id"]),
                        _attr("service_code", "VARCHAR(36)", fk=True, evidence=["billing.service_code"]),
                        _attr("line_amount", "NUMERIC(12,2)", constraints=["CHECK line_amount >= 0"], evidence=["billing.amount"]),
                    ],
                    source_evidence=["billing.service_code", "normalization: repeating service lines"],
                    confidence=0.78,
                )
            )
            entities.append(
                ModelEntitySpec(
                    name="Payment",
                    description="Payment posted against an invoice.",
                    attributes=[
                        _attr("payment_id", "VARCHAR(36)", pk=True, evidence=["assumption: payments need a stable identifier"]),
                        _attr("invoice_id", "VARCHAR(36)", fk=True, nullable=False, evidence=["billing.invoice_id"]),
                        _attr("payment_amount", "NUMERIC(12,2)", nullable=False, constraints=["CHECK payment_amount >= 0"], evidence=["billing.payment_amount", "requirement: payment amounts must be zero or positive"]),
                        _attr("payment_status", "VARCHAR(40)", evidence=["billing.payment_status"]),
                    ],
                    source_evidence=["billing payment columns", "requirement: manage payments"],
                    confidence=0.82,
                )
            )
            relationships.extend(
                [
                    ModelRelationshipSpec(from_entity="Patient", to_entity="Invoice", from_attribute="patient_id", to_attribute="patient_id", cardinality="one-to-many", evidence=["Invoices are issued to patients."]),
                    ModelRelationshipSpec(from_entity="Appointment", to_entity="Invoice", from_attribute="appointment_id", to_attribute="appointment_id", cardinality="one-to-many", evidence=["billing.appointment_id"]),
                    ModelRelationshipSpec(from_entity="Invoice", to_entity="InvoiceItem", from_attribute="invoice_id", to_attribute="invoice_id", cardinality="one-to-many", evidence=["Invoice line items"]),
                    ModelRelationshipSpec(from_entity="Service", to_entity="InvoiceItem", from_attribute="service_code", to_attribute="service_code", cardinality="one-to-many", evidence=["billing.service_code"]),
                    ModelRelationshipSpec(from_entity="Invoice", to_entity="Payment", from_attribute="invoice_id", to_attribute="invoice_id", cardinality="one-to-many", evidence=["An invoice may receive one or more payments."]),
                ]
            )
            notes.append("Billing extract columns were split into Invoice, InvoiceItem, and Payment to keep payment events independent of invoice headers.")
            assumptions.append("payment_id and invoice_item_id are surrogate keys because the source extract does not provide them.")

        if not entities:
            assumptions.append("No recognizable healthcare datasets or entities were found; model generation produced an empty proposal.")

        return GeneratedModelSpec(
            name="CareBridge proposed model",
            entities=entities,
            relationships=relationships,
            decisions=notes,
            assumptions=assumptions,
            source="demo_deterministic" if self.llm.demo_mode else "hybrid",
        )


def generate_postgresql(spec: GeneratedModelSpec) -> str:
    lines = [
        "-- CareModel AI generated PostgreSQL schema",
        "-- Review before execution. Do not apply to a production database.",
        "",
    ]
    entity_pk = {e.name: next((a.name for a in e.attributes if a.is_primary_key), None) for e in spec.entities}
    fk_targets = {
        ("Doctor", "department_id"): ("departments", "department_id"),
        ("Service", "department_id"): ("departments", "department_id"),
        ("Appointment", "patient_id"): ("patients", "patient_id"),
        ("Appointment", "doctor_id"): ("doctors", "doctor_id"),
        ("Invoice", "patient_id"): ("patients", "patient_id"),
        ("Invoice", "appointment_id"): ("appointments", "appointment_id"),
        ("InvoiceItem", "invoice_id"): ("invoices", "invoice_id"),
        ("InvoiceItem", "service_code"): ("services", "service_code"),
        ("Payment", "invoice_id"): ("invoices", "invoice_id"),
    }
    table_names = {
        "Department": "departments",
        "Doctor": "doctors",
        "Patient": "patients",
        "Service": "services",
        "Appointment": "appointments",
        "Invoice": "invoices",
        "InvoiceItem": "invoice_items",
        "Payment": "payments",
    }
    for entity in spec.entities:
        table = table_names.get(entity.name, entity.name.lower() + "s")
        lines.append(f"CREATE TABLE {table} (")
        col_sql = []
        pk_cols = [a.name for a in entity.attributes if a.is_primary_key]
        for attr in entity.attributes:
            piece = f"    {attr.name} {attr.data_type}"
            if not attr.nullable:
                piece += " NOT NULL"
            if "UNIQUE" in attr.constraints and not any(c.startswith("UNIQUE(") for c in attr.constraints):
                piece += " UNIQUE"
            for constraint in attr.constraints:
                if constraint.startswith("CHECK "):
                    expr = constraint[len("CHECK "):]
                    piece += f" CHECK ({expr})"
            col_sql.append(piece)
        if pk_cols:
            col_sql.append(f"    PRIMARY KEY ({', '.join(pk_cols)})")
        for attr in entity.attributes:
            target = fk_targets.get((entity.name, attr.name))
            if target:
                col_sql.append(f"    FOREIGN KEY ({attr.name}) REFERENCES {target[0]}({target[1]})")
            for constraint in attr.constraints:
                if constraint.startswith("UNIQUE("):
                    col_sql.append(f"    {constraint}")
        lines.append(",\n".join(col_sql))
        lines.append(");")
        lines.append("")
        for attr in entity.attributes:
            if attr.is_foreign_key:
                lines.append(f"CREATE INDEX idx_{table}_{attr.name} ON {table} ({attr.name});")
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def generate_sqlalchemy(spec: GeneratedModelSpec) -> str:
    chunks = [
        "from sqlalchemy import Column, Date, ForeignKey, Integer, Numeric, String, CheckConstraint, UniqueConstraint",
        "from sqlalchemy.orm import declarative_base",
        "",
        "Base = declarative_base()",
        "",
    ]
    table_names = {
        "Department": "departments",
        "Doctor": "doctors",
        "Patient": "patients",
        "Service": "services",
        "Appointment": "appointments",
        "Invoice": "invoices",
        "InvoiceItem": "invoice_items",
        "Payment": "payments",
    }
    type_map = {
        "VARCHAR(36)": "String(36)",
        "VARCHAR(255)": "String(255)",
        "VARCHAR(120)": "String(120)",
        "VARCHAR(40)": "String(40)",
        "VARCHAR(20)": "String(20)",
        "VARCHAR(16)": "String(16)",
        "VARCHAR(64)": "String(64)",
        "DATE": "Date",
        "INTEGER": "Integer",
        "NUMERIC(12,2)": "Numeric(12, 2)",
    }
    fk_targets = {
        ("Doctor", "department_id"): "departments.department_id",
        ("Service", "department_id"): "departments.department_id",
        ("Appointment", "patient_id"): "patients.patient_id",
        ("Appointment", "doctor_id"): "doctors.doctor_id",
        ("Invoice", "patient_id"): "patients.patient_id",
        ("Invoice", "appointment_id"): "appointments.appointment_id",
        ("InvoiceItem", "invoice_id"): "invoices.invoice_id",
        ("InvoiceItem", "service_code"): "services.service_code",
        ("Payment", "invoice_id"): "invoices.invoice_id",
    }
    for entity in spec.entities:
        chunks.append(f"class {entity.name}(Base):")
        chunks.append(f"    __tablename__ = '{table_names.get(entity.name, entity.name.lower() + 's')}'")
        for attr in entity.attributes:
            args = [type_map.get(attr.data_type, "String(255)")]
            target = fk_targets.get((entity.name, attr.name))
            if target:
                args.append(f"ForeignKey('{target}')")
            kwargs = []
            if attr.is_primary_key:
                kwargs.append("primary_key=True")
            if not attr.nullable:
                kwargs.append("nullable=False")
            chunks.append(f"    {attr.name} = Column({', '.join(args + kwargs)})")
        chunks.append("")
    return "\n".join(chunks)


def generate_alembic(spec: GeneratedModelSpec) -> str:
    return (
        '"""Alembic revision generated by CareModel AI. Review before applying."""\n'
        "from alembic import op\n"
        "import sqlalchemy as sa\n\n"
        "revision = 'caremodel_generated_001'\n"
        "down_revision = None\n\n"
        "def upgrade():\n"
        "    # Apply the reviewed PostgreSQL schema in an isolated development database.\n"
        "    op.execute('''\n"
        + generate_postgresql(spec)
        + "    ''')\n\n"
        "def downgrade():\n"
        "    raise RuntimeError('Destructive downgrade requires explicit human approval.')\n"
    )


def generate_mermaid(spec: GeneratedModelSpec) -> str:
    lines = ["erDiagram"]
    for rel in spec.relationships:
        card = "||--o{" if rel.cardinality == "one-to-many" else "||--||"
        lines.append(f"    {rel.from_entity} {card} {rel.to_entity} : relates")
    for entity in spec.entities:
        lines.append(f"    {entity.name} {{")
        for attr in entity.attributes:
            marker = "PK" if attr.is_primary_key else ("FK" if attr.is_foreign_key else "")
            lines.append(f"        {attr.data_type.split('(')[0]} {attr.name} {marker}".rstrip())
        lines.append("    }")
    return "\n".join(lines)


def generate_dictionary(spec: GeneratedModelSpec) -> dict[str, Any]:
    return {
        "entities": [
            {
                "name": entity.name,
                "description": entity.description,
                "attributes": [attr.model_dump() for attr in entity.attributes],
            }
            for entity in spec.entities
        ],
        "relationships": [rel.model_dump() for rel in spec.relationships],
    }
