# Implement the requested change

## Bound the outcome

Start with the request, authorized paths and checks, accepted behavior and
architecture, direct dependencies, non-goals and existing work. Reuse decisions
and supplied cases. Keep the evidence for a defect separate from the source
of expected behavior and permission to fix it. A refactor preserves behavior.
For a correction, identify what should change and what must stay unchanged.

Inspect the target and relevant callers before editing. Confirm the permitted
module, dependencies and direct callers, even when the request says “small”.
Resolve only unclear inputs. Route an unexplained symptom to diagnosis,
an unsettled business term or invariant to the domain owner, and a missing
technical or compatibility decision to the architecture owner. Carry the
original authority, evidence and open question even when no matching skill
is installed. Preserve unrelated work and continue independent authorized parts.

## Choose the smallest scope that contains the goal

| Scope | When it fits | Capability for selected knowledge |
| --- | --- | --- |
| Local | One technical operation on a class, object, method, symbol or query plus its direct callers and immediate tests. Public behavior, responsibility, dependency direction, lifetime and transaction boundaries stay within accepted contracts. | `local-change` |
| Coordinated | One behavior or refactor requiring several responsibilities to move together, an accepted public or domain contract change, or concrete tests as the deliverable. | `implementation` |

Extracting a private helper, fixing a method inside a public class, renaming
a private symbol across several direct callers or tuning one query can stay
local within that radius. Delivering the entire read behavior uses query mode.
Even one file can change a public API, event, data contract or business term.
Coordinate such changes, a public or domain type or interface, broad namespace
moves, module consolidation and changes to ownership, dependencies, lifetimes
or transaction boundaries. Reuse accepted decisions. Adding a type alone
does not reopen the design.

Before the first edit outside a local scope, identify the new impact, affected
callers, acceptance and checks. If the original permission and settled decisions
cover it, continue here under coordinated scope. Keep prior evidence where
valid and recheck the applicable knowledge selection. Otherwise pause the
affected work and name the missing decision. Preserve explicit scope limits.
Do not split a coordinated change into per-method assignments.

For **local** work, follow the steps below directly. For **coordinated** work,
choose one primary mode and read only its reference.

| Mode | Main responsibility |
| --- | --- |
| [Command](modes/command.md) | Change application state. |
| [Query](modes/query.md) | Return a result without domain-state mutation. |
| [Reactor](modes/reactor.md) | React to an event, project state or integrate an effect. |
| [Generic](modes/generic.md) | Other bounded behavior, coordinated refactoring or test-only implementation. |

When the deliverable is tests alone, use coordinated generic mode even for a
command or event scenario. Tests accompanying a change stay with its scope
and mode. For concrete designs use [test handoff](test-handoff.md). For an
authorized repair of findings or failed checks use [remediation](remediation.md).
Both can apply together. Reuse complete inputs and existing authorization.

## Select only relevant knowledge

For each requested or required package, select the `knowledge_consumption`
row for the current scope in [package metadata](../skill-package.yaml).
Then follow the [knowledge protocol](knowledge.md) with `implement` and the
selected capability. Skip unrequested packages unless the target requires them.

| Scope | Applicable consumption IDs for packages with separate scopes |
| --- | --- |
| Local | `common-local-change`, `dotnet-local-change`, `testing-local-change` |
| Coordinated | `common-implementation`, `dotnet-implementation`, `testing-implementation` |

Never pool the two rows for a package or fall back to the other scope.
When the scope changes, select again. A binding must cover the new capability.
For other packages with a single shared consumption, check the capability on
the guide and each named resource separately. Match the actual task, target
technology, operation, selectors and authority. A file suffix cannot select
a technology. Missing required coverage blocks only the dependent judgment.

## Edit and verify

1. Check project rules, permitted editor, current files, tests and enforcement.
   Identify hidden effects, lifetime, transaction and data risks. For structural
   changes verify the worktree, project or solution, toolchain, index freshness
   and exact operation before relying on tools. Capture inbound references and
   diagnostics. Prefer applicable semantic refactoring. A rename alone cannot
   consolidate projects. Check callers, project and package wiring, dependency
   direction, discovery and diagnostics afterward. If a required operation
   is unavailable, use an authorized equivalent that preserves its checks
   or stop the affected edit.
2. Make the smallest coherent edit. Preserve write ownership, independent
   revisions and receipts, including when code moves into a shared module.
   Explain how any changed boundary is enforced. For an adopted analyzer,
   check its configuration and actual coverage. For example, a direct-call
   check can miss a second clock read in a helper. If two records require one
   decision time, verify one clock read and compare both values to the known
   first instant of an advancing clock.
3. Retain every accepted case and independent expectation. Reuse existing
   protection where adequate. Test uncovered requirements, boundaries and defects.
   Ask before adding unsourced cases or assertions. A sourced boundary needs
   no further approval. Follow the real action and check required outcomes
   without relying on incidental structure. Assert each required field.
   Keep the real subject in the test and derive expectations independently
   of its implementation.
4. Reconcile planned checks with the actual diff, including parsed prose,
   configuration and generated output. Run applicable mandatory and requested
   checks under the target's rules. Use the authorized commands, working
   directory, prerequisites and output scope. Run settled checks directly.
   Verify required builds and behavior separately. Use [testing guidance](testing.md)
   when choosing a boundary, using TDD or performing authorized mutation testing.
   Reuse evidence only for unchanged claims, inputs, dependencies and environment.
   Explain why, retain earlier failures and recheck affected claims.
   Compare the actual subject, fixtures, assertions and environment.
   Changing a stage label alone cannot refresh a result or invalidate it.
   For unavailable tools or permissions, report the affected check as
   blocked or unrun. Never acquire credentials or weaken safeguards.
5. Check scope and acceptance against the final diff. Keep uncovered behavior,
   unavailable tools and uncertainty explicit. Compilation, a fixture run or
   zero discovered cases cannot prove real integration. Retain applicable
   independent review, security and release gates.

## Report the result

Give the goal, selected scope and reason, primary mode if used, relevant
sources and authority, changed files, callers and compatibility impact.
Map supplied case IDs to the actual action, assertions and result. Include
finding dispositions when applicable, commands, subject, working context,
results, reuse rationale, skipped or blocked checks with reasons and any
concrete remaining decision. Keep the result in the conversation unless an
authorized destination is selected.

Implementation cannot confer independent review, compliance, adoption or
external delivery. For an authorized commit, keep behavior and tests together
or preserve genuine test-first history. Follow target message and tree checks.
Commit, push, PR, merge, publication and tracker operations retain their own
authorization.
