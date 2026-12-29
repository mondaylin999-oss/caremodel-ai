# Agent design

Each agent has a name, allowed tools, structured output, status, and error handling. Agents cannot execute arbitrary commands or write to a production database.

## Orchestrator

The orchestrator:

- Maintains workflow state
- Passes validated outputs between agents
- Retries crashed agents up to a fixed limit
- Stops when human review is required
- Resumes after decisions
- Caps automatic correction cycles

## Status values

Waiting, Running, Completed, Failed, Requires human review, Skipped.

## Output classes

The UI distinguishes:

1. AI-generated or demo suggestions
2. Deterministically verified results
3. Human-approved decisions
