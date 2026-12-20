# ADR Index

This directory retains governance documents and proposed or accepted structural decisions.

## Decision Records

| ADR | Title | Status | Date | Related Work |
| --- | --- | --- | --- | --- |
| [ADR-001](ADR-001-separate-source-config-from-downstream-templates.md) | Separate Source Repository Configuration From Downstream Templates | Accepted | 2026-07-23 | [`CFG-001` (historical backlog)](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/526150aa6e966a8924bce07b2a9c89a71b7370f4/.dev/backlog/items/CFG-001.yaml) |

## ADR Guidance

See [ADR governance](README.md) for this directory's scope. The status and
naming rules below describe Markdown records such as ADR-001.

The installed [adr-author](../../.ai/core/skills/adr-author/SKILL.md) provides
[guidance on when to create an ADR](../../.ai/core/skills/adr-author/references/WHEN-TO-CREATE-ADR.MD).
With the [project configuration](../../.ai/project/framework.json), the skill
queries `*.adr.json` in this directory and uses its
[template](../../.ai/core/skills/adr-author/templates/adr.md) to render those
records. Look up Markdown decisions in the table above.

## Status Rule

- Add `ADR-###-<topic>.md` for a new significant structural decision.
- When a decision is fully incorporated into `.dev/standards/`, `.dev/guides/`, or `.ai/`, this index may mark it as retired/landed.
- When there is no active decision record to retain, `INDEX.md` may remain a catalog of governance documents only.

## Naming Rule

- Filename format: `ADR-###-<topic>.md`
- Use a three-digit sequence number for `###`.
- Use English kebab-case for `<topic>`.
