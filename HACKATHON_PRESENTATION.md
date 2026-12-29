# CareModel AI — presentation notes

## 1. Problem

Healthcare organizations store operational data in disconnected files that are hard to model safely.

## 2. Target users

Clinic operations leads, healthcare data engineers, and implementation teams modernizing a local information system.

## 3. Existing workflow limitations

Manual mapping is slow, hard to audit, and easy to get wrong when identifiers or business rules conflict.

## 4. Proposed solution

An agentic workspace that reads requirements, profiles data, proposes a model, validates it, and asks a human when evidence is insufficient.

## 5. Multi-agent architecture

Nine agents with narrow responsibilities, coordinated by an orchestrator that preserves history and stops for review.

## 6. AI engineering approach

Use AI or labeled demo logic for interpretation. Use deterministic code for quality metrics, SQL checks, and test execution.

## 7. Human-in-the-loop design

Ambiguous relationships, contradictions, and repeated validation failures become review requests with evidence and consequences.

## 8. Validation strategy

Generated SQL is parsed, restricted, executed in isolation, and tested with sample inserts and constraint checks.

## 9. Feasibility

The CareBridge demo runs locally with synthetic files and does not require a paid API key.

## 10. Potential impact

The prototype shows how a small team could shorten the path from messy extracts to a reviewable schema. No real-world impact statistics are claimed.

## 11. Demo workflow

Upload or open seeded files, run agents, inspect quality issues, approve decisions, export SQL and the report.

## 12. Future scope

Standards mapping packs, lineage, additional providers, and stronger governance controls.
