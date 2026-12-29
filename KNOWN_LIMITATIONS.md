# Known limitations

- This is a prototype, not a production or certified healthcare system.
- Demo mode uses deterministic extractors, not a live LLM.
- Terminology mapping is name-based and does not implement FHIR, ICD, or SNOMED validation.
- The model architect is evidence-driven for the CareBridge demonstration and general tabular projects, but it is not a universal schema synthesizer for every healthcare domain.
- ER diagram PNG export is not included; SVG export is available.
- Generated SQL is previewed and tested in isolation. It is not applied to a production database.
- Frontend automated tests cover key UI components rather than every page-level browser flow.
- No regulatory compliance assessment has been performed.
