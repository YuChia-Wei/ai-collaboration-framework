# Shared development methods, rules and templates

`engineering-common` is the installation ID for shared development methods,
rules and templates. Software engineering also includes testing, operations
and technology-specific work. Packages group resources a project can select
together. Installation alone does not adopt rules, select technology, activate
a skill, run tools or copy examples into product code.

Load task-relevant resource IDs through the explicit installed selection and the
target-owned authority. Missing authority or specialist coverage remains unresolved;
no source-checkout fallback is allowed. The content metadata describes availability,
not runtime execution. Resource/member references are relative to the containing
member; catalog owner paths are relative to the catalog at the package root.
Embedded normative Markdown uses its declared semantic owner's relative base.
Resolve a resource ID through the verified index. For example, the GWT handoff
keeps its original ID even though its file now lives in `bdd/`.

`target-authority:<name>` is a descriptive input parameter, not a path or executable
command. The caller must supply the matching target-owned method, policy or tool
through its existing binding. A source-provenance marker is inert history and must
never be loaded as an installed dependency. Target project paths in illustrative
layouts/configuration examples refer only to the target and are not bundled inputs.

## Rule identity

The catalog retains AICTX-EVIDENCE-001, ASSESSMENT-ARTIFACT-001 and
TECH-SELECT-001. Applicability and override policy remain with those records and
target adoption; optional installation creates no new approval or artifact mandate.

## Choose a development method

| Decision | Start here |
| --- | --- |
| Which uncertainty should we resolve with the people involved? | [Collaborative discovery](discovery/collaborative-discovery.md) |
| Which example separates two interpretations of a product rule? | [Specification by Example](discovery/specification-by-example.md) |
| How do we express an agreed behavior or connect it to an automated check? | [Behavior-driven development](bdd/README.md) |
| Who owns the invariant, and what must stay consistent? | [Domain-driven design](ddd/README.md) |

An example may already answer the question. Preserve its source and status.
There is no required sequence of methods.

## Contents

The metadata lists every member and resource. Use the following entrypoints
to select the topic for the current task.

- Content metadata: `content-package.yaml`
- [engineering-rule-catalog.yaml](engineering-rule-catalog.yaml)
- [references/ENGINEERING-IDENTITY-CONTRACT.md](references/ENGINEERING-IDENTITY-CONTRACT.md)
- [Map Given/When/Then steps to assertions](bdd/gwt-test-handoff.md)
- [references/PROMPT-PORTABILITY-RULES.md](references/PROMPT-PORTABILITY-RULES.md)

## Where testing fits

Use DDD to locate responsibility for an invariant. Specification by Example
lets a team agree on a concrete case and reuse it in a specification and
checks. BDD connects shared discovery and formulation to automation. These
practices can share the same example. Keep one product decision and reuse
its identity across the activities that need it.

The optional `testing` package covers general test handoff, mutation analysis,
journeys, fixtures, cross-implementation checks and performance evidence.
Either package can be selected alone. Technology packages own runner conventions
and tool examples. The project owns requirements, actual tests and run records.

## Additional task-selected references

These references are optional guidance and templates. Read only the selected
subject; their presence does not require an extra artifact, skill or technology.

- [domain-language/README.MD](domain-language/README.MD)
- [domain-language/templates/aggregate-vocabulary-template.md](domain-language/templates/aggregate-vocabulary-template.md)
- [domain-language/templates/bounded-context-language-template.md](domain-language/templates/bounded-context-language-template.md)
- [domain-language/templates/domain-event-language-template.md](domain-language/templates/domain-event-language-template.md)
- [operations/CONTEXT-MAP-GUIDE.MD](operations/CONTEXT-MAP-GUIDE.MD)
- [operations/EVENT-CATALOG-GUIDE.MD](operations/EVENT-CATALOG-GUIDE.MD)
- [operations/MQ-TOPOLOGY-GUIDE.MD](operations/MQ-TOPOLOGY-GUIDE.MD)
- [operations/RUNBOOK-GUIDE.MD](operations/RUNBOOK-GUIDE.MD)
- [references/ARTIFACT-DESIGN-REVIEW-CONTRACT.md](references/ARTIFACT-DESIGN-REVIEW-CONTRACT.md)
- [references/AUTHORING-BOUNDARY-CONTRACT.md](references/AUTHORING-BOUNDARY-CONTRACT.md)
- [references/IMPLEMENTATION-SCOPE-ROUTING-CONTRACT.md](references/IMPLEMENTATION-SCOPE-ROUTING-CONTRACT.md)

## Context methods

- [Context Resource Ownership](references/CONTEXT-RESOURCE-OWNERSHIP.md)
- [Skill And Sub Agent Taxonomy](references/SKILL-AND-SUB-AGENT-TAXONOMY.md)
- [Technology Selection Policy](references/TECHNOLOGY-SELECTION-POLICY.md)
