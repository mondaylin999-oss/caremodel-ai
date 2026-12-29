# AI engineering

## Provider abstraction

`agents/llm.py` reads `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, and `LLM_BASE_URL`. Provider-specific HTTP calls stay in that module.

## What is deterministic

- Duplicate detection
- Missing-value calculations
- Date and type checks
- Foreign-key and orphan detection
- SQL safety checks
- Isolated schema execution
- Sample primary-key and foreign-key tests

## What may use an LLM

- Requirement understanding
- Semantic mapping
- Ambiguity detection
- Model suggestions
- Explanations
- Documentation drafting

If the provider is unavailable, the workflow continues in labeled demo mode.

## Prompt hygiene

Prompts live in `agents/prompts/`. Agents receive extracted text and profiles, not unrestricted filesystem or shell access. Patient-level values are not written to application logs.
