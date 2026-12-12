# Agent Execution Guardrails Contract

This contract governs bounded delegation in this source repository. The
[source development policy](../standards/SOURCE-DEVELOPMENT-POLICY.md) owns
validation selection and conditional independent review. A role name, duration
or terminal label does not create an additional validation or admission gate.

## Bounded assignment

Give the worker the owning skill, purpose, input revision, allowed reads/writes,
non-goals, expected result, stop conditions and integration owner. State actual
authorization and any explicit execution limit. Resolve only an applicable
role; a static profile or configuration is not proof of an invocation.

For registered purposes, resolve `.ai/project/sub-agent-registry.json` and verify
the selected project package/runtime projection before delegation. Supply that
package's actual role path; do not substitute a similarly named framework role.
Keep custom packages in `.ai/project/sub-agents/` and use explicit routes for
overlapping capabilities. Preserve unknown entries. Distinguish upstream
coverage, owner adoption, file readback and runtime activation. See
[sub-agent management](../../docs/sub-agent-management.md). Registry metadata cannot grant installer ownership or prove adoption.

Use [.ai/project/sub-agent-policy.json](../../.ai/project/sub-agent-policy.json)
to choose model and effort by task. Astra and Opus require separate explicit
authorization. Honor an explicit user choice within permitted limits.
Provide the task, model, effort, selection reason and authority. Never inherit
the parent model. Use fresh bounded context when a full-history fork cannot
override the model. Check runtime overrides, including custom profile pins
and forced Claude settings. Missing policy, unavailable selection or unresolved
conflicts stop that delegation.

Check the actual invocation identity and report any unknowns separately
from requested settings. Configuration proves neither usage nor billing.
A role name grants no spending or privilege permission.

Keep one tracked writer per worktree. The parent stays read-only while a
delegated writer owns it. Reviewers do not repair their own findings. Stop
the affected operation if ownership, authority or isolation is unclear.

## Independent review

Apply [source development rule 6](../standards/SOURCE-DEVELOPMENT-POLICY.md#eight-source-rules)
to select independent review and record its result. Supply the reviewer a
clean immutable commit, explicit base-to-head diff, acceptance criteria and
governing rules. Keep the reviewer read-only. Return affected fixes for
verification under that same rule.

## Selected validation and retries

Follow [test selection](../standards/SOURCE-DEVELOPMENT-POLICY.md#decide-before-running-a-test)
and [execution and retry rules](../standards/SOURCE-DEVELOPMENT-POLICY.md#reuse-and-stop-conditions).
Return actual outcomes, evidence and limitations to the integration owner.

## Historical context — NOT AN EXECUTION TRIGGER

The [earlier guardrails contract](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/ba28cdbc3d7001dfb101cacba5e8f71406919797/.dev/contracts/AGENT-EXECUTION-GUARDRAILS-CONTRACT.md)
describes legacy packet, lease, preflight and ledger formats. Its presence is
not permission or a requirement to execute them. Retained records keep their
original meaning. Only an explicitly selected legacy/release obligation may
select that compatible revision and verified tooling; unavailable routes stay
unavailable. This cleanup does not waive security, recovery or publication duties.
