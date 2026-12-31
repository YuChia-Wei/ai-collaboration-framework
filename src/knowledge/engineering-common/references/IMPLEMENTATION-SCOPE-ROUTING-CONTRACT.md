# Implementation scope routing

For authorized implementation, use `code-implementer` when installed.
Otherwise retain the project's authorized route. Choose the scope from
the change in behavior and responsibility.
The user need not know the scope names or the number of affected files.

| Situation | Scope or next decision |
| --- | --- |
| One technical operation with direct callers and immediate tests | Local, including a private helper if the responsibility, behavior, dependencies, lifetime and transaction boundaries remain within the accepted design. |
| One coordinated behavior or refactor, public contract change, or executable tests as the outcome | Coordinated. Choose a command, query, reactor or generic mode. Test-only work uses generic. |
| Unexplained symptom | Diagnose it before selecting a repair. Use `diagnostic-analyst` when available. Diagnosis grants no edit authority. |
| Missing business language, state ownership or invariant | Take the specific question to the domain owner, using `domain-model-designer` when available. |
| Missing compatibility, dependency, lifetime or consistency decision | Resolve the technical decision against accepted behavior with the architecture owner, using `software-architect` when available. |
| Independent or still unbounded goals | Bound and sequence the outcomes through the project-selected coordination route. |

Clarify an unknown target, operation or permitted radius first. A private
symbol rename with multiple callers can stay local. A public API, data,
event or business-language rename can affect consumers even with a one-line
diff. Coordinate public or domain types under the accepted design. Adding a
type alone does not require fresh architecture work. Send a known question
directly to its owner even across services. A new document is needed only
when requested or when it supplies a missing input.

Reassess before the first wider edit. Carry the target, scope, original
permission, applicable rules, accepted decisions, findings and checks forward.
Continue within existing authorization when it covers the wider work. Resolve
only missing decisions with the responsible owner. Do not expand a saved
knowledge binding or infer permission from a finding.

Keep local edits and verification under one implementation owner. A separable
subtask may be handed off within project authority. Pass the sources, actual
permission, remaining question and checks even if a named skill is absent.
Keep future repair proposals separate from required handoffs. Preserve
target-selected tests, independent review and compliance responsibilities.
