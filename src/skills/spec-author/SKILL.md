---
name: spec-author
description: Draft or normalize System Specifications and Behavior Scenarios from sourced requirements, accepted design and concrete examples. Preserve general contracts, representative histories, identities and unresolved decisions without inventing authority.
---

# Spec Author

Use `draft` or `normalize` for either authoring goal: **System Specification**
(scoped general contracts, data semantics, invariants and rejection effects) or
**Behavior Scenarios** (sourced representative normal/rejected histories, including
event-driven behavior). A scenario can be the complete requested output; it does
not require drafting a production specification first. Public operations remain `draft` and `normalize`;
read [the authoring method](references/authoring.md).
When no target template is supplied, select only the relevant prose default:

- [Behavior Scenarios](references/behavior-scenarios-template.md), standalone or embedded
- General System Specification: compose only the needed contract sections below for the selected scope
- [Production/use-case specification](references/production-template.md)
- [Entity/value-object specification](references/entity-template.md)
- [Adapter/interface specification](references/adapter-template.md)

Optional [presentation guidance](references/spec-guide.md) and
[organization guidance](references/spec-organization-guide.md) adapt to the
selected target format and location; they impose no new record family.

Reuse accepted designs without requiring the designer to repeat completed work.
Missing design decisions may remain explicit in a provisional draft when the
caller requests it; do not present inferred ownership or mechanisms as accepted.

The default human reading view is a **product behavior manual** that follows
business flows and links both knowledge responsibilities. It can be the same
document with short embedded scenarios or an entry linking separate histories;
no duplicate files, fixed filename or separate authoring operation is required.

General contracts and concrete scenarios have distinct responsibilities. Keep exploratory examples provisional;
identify the target's rule owner and authorized editors. Inline scenarios are
allowed; no additional skill, scenario file or notation is required. Follow the
[scenario method](references/authoring.md#rules-and-cross-operation-examples)
when a reader must reconstruct a product history.

Formal-test specifications and all test-design outputs belong to `test-designer`.
System specifications still retain observable acceptance and references to
existing test designs where relevant; verifiability is part of their contract.
If explicit skill selection conflicts with the requested artifact, resolve the
bounded mismatch with the caller rather than silently switching ownership or output.
There is no mandatory sequence of requirement, design, specification and tests.

Templates are ordinary prose guidance, not machine schemas. Honor a selected
target schema/version, template and destination. Without a destination, return
conversation output. This package has no configuration, store, tool or mandatory
programming runtime. For requested optional method knowledge, follow the
[verified resource protocol](references/knowledge.md) and metadata-4 allowlist.
Missing coverage is unavailable without source fallback; selection does not adopt rules.

Authoring does not approve business or architecture decisions, implement code,
execute tests, establish acceptance or prove specification compliance.
