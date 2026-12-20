# ADR Governance

This directory is the architecture decision governance area. It is not the daily rules entry point.

## Purpose

This directory retains structural decisions and their rationale.

## Usage

Start with the [ADR index](INDEX.md) for the decision catalog, retained status
and links to the installed skill's guidance and rendering template.

## Boundary

- Put current implementation rules under `.dev/standards/`.
- Put human-facing workflow guides under `.dev/guides/`.
- For daily workflow records, follow the [SQLite store policy](../standards/WORKFLOW-STORE-POLICY.md).
  The Git records under `.dev/workflows/` preserve historical evidence.
- Use ADRs for structural decisions and rationale, not for routine checklists or tutorials.
