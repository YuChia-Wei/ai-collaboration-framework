# Source Development Policy

**Source repository only.** The owner adopted the source cutover on 2026-10-02
and native GitHub path filters on 2026-10-04. The 2026-10-18 decision in
[#461](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/461)
simplifies validation and replaces superseded operating instructions.
The [original adoption record](../workflows/2026-10-02-source-development/adoption.md)
retains its historical evidence. A policy decision is not CI success,
independent review, integration, publication or downstream adoption.

## Scope and retained authority

This policy owns ordinary development in this framework source repository,
including skills, schemas, tools, distribution, tests and source governance.
Use the [source and installation boundary](AI-CONTEXT-BOUNDARY.md#framework-source-repository-exception)
to identify the subject of a request before choosing an execution tool.
Framework changes for downstream rule maintenance are separate
under [#463](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/463);
this source policy does not implement or adopt that Feature.

Released target semantics, published assets, selected release phases, active
legacy execution/recovery records and credential owners retain their authority.
Ordinary source work does not restore removed tools or migrate historical
records. See the non-executable historical boundary below only when a retained
obligation is explicitly selected.

## Eight source rules

1. Bind material work to an online Issue and explicit owner approval under the
   [workflow gate](WORKFLOW-GATE-POLICY.md#work-item-binding-contract). Keep
   planning, execution, integration, publication and adoption distinct.
2. Use a dedicated branch and one tracked writer per worktree; preserve unrelated
   changes. Edit the actual source owner within authorization. Keep project
   configuration and released support with their owners; do not invent tooling.
3. Before running tests, inspect the actual change and select only needed local
   checks using the rules below. The PR hosted gate remains fixed: GitHub's
   native `src/**` and `tools/**` filters select `python -I -B tests/run.py`.
   No Git-diff classifier, file-count gate or automatic high-cost matrix is used.
4. Record source identity, actual commands/results, retained failures, relevant
   limitations and next action in the existing work record. Distinguish static,
   fixture, local, hosted, installation and actor evidence. No result establishes
   more than it observed; failed, blocked, not-run and unknown are not passed.
5. Inspect the diff and validate the complete planned commit message before a
   coherent commit. Retain grammar, workflow identity when selected, and truthful
   AI attribution. Push, PR and integration need their actual authorization.
   Validate applicable PR-added authored commits without an aggregate gate or
   rewriting provider-native history.
6. Ordinary changes need author inspection and maintainer PR acceptance. Changes
   to authority, security, credentials, publication, installation or recovery
   additionally need independent scoped read-only review of an immutable diff,
   acceptance criteria and governing rules. Record reviewer, full commit,
   findings and disposition. Author inspection is not independent review.
   Relevant changes require affected review again; identity-only drift needs
   comparison of the reviewed diff and rules, not another review. No legacy
   receipt, preflight, packet or lease is required. Policy changes cannot lower
   their own review or admission standard.
7. For PRs selected by the native `src/**` or `tools/**` filters, require actual
   current-head `Source change gate` success before integration. Outside those
   paths the source CI context is not applicable, never a fabricated pass.
   Retain fresh PR head/base, effective reviews and actual required checks.
   Respect provider protection without implicitly changing it. Use final or
   deferred intent for each delivered Issue; read integration, Issue and
   Project state separately. Administrative closure of accepted integrated work
   requires explicit owner authority, not an invented historical closing keyword.
8. Preserve published support, recovery records, historical evidence, credentials
   and external-setting ownership. A source PR never implicitly publishes,
   installs, changes protection or resolves provider defects. Use only explicitly
   selected compatible legacy/release procedures; no unavailable route is passed.

## Decide before running a test

For C# edits, follow the [.NET formatting standard](DOTNET-FORMATTING.md).
Format the selected files before final validation and judge any subsequent
formatting changes by their actual effect under the rules below.

### Test technology and boundary

This repository's .NET components use standard .NET test frameworks (such as
xUnit, NUnit or MSTest), with discoverable cases and native test-runner results.
Do not use Python to invoke .NET component tests or replace a test framework
with a custom console assertion runner. Shell/PowerShell test logic is an
exception only when a concrete requirement cannot be exercised by the native
.NET testing solution; record that limitation and the bounded exception.
CI shell steps that invoke `dotnet test`, build or publish are ordinary command
orchestration, not an alternative test implementation.

Choose the smallest test boundary that proves the behavior. Unit and component
cases cover local rules with independent expected values. An integration or
end-to-end case must identify the necessary real interaction and why a smaller
boundary is insufficient. A CLI product does not require every semantic case
to launch the CLI, restore projects or load a full workspace. Retain actual
SDK/MSBuild, OS and published-artifact checks where those interactions are the
claim, using only the necessary fixture. Do not improve apparent runtime by
dropping meaningful assertions, sharing mutable fixtures across incompatible
cases, increasing timeouts, or merely translating an expensive foreign-language
runner into C#.

Purpose-built test tools remain valid for their intended boundary: for example,
k6 for load tests and Playwright for browser behavior. Their language is not a
cross-language component-test wrapper and does not make them an exception to
justify. Select such tests for an actual affected behavior, not because the tool
is available. These are this source project's rules; reusable skills and managed
installation updates are separate product/adoption work.

### Necessity and execution

At task planning, identify validation purpose, expected evidence, trigger and
execution point. Distinguish mandatory gates and accepted acceptance requirements
from checks conditional on anticipated impact. Schedule shared checks at the
appropriate integration point rather than once per task, unless actual changes
or required gates justify repetition. Use the existing plan or task output.

During implementation, reconcile that plan with the actual diff, semantics and
direct dependencies; confirm necessity before execution. After the change,
confirm required acceptance evidence is complete. Bug reproduction, TDD and
incremental checks may run before or during edits for a concrete purpose.
A preliminary decision does not freeze the test plan. Return wider impacts to
the coordination owner; changes to accepted requirements need their owner's
decision. Do not silently cancel mandatory gates or accepted acceptance.
The presence of an edit, file extension, directory, commit or workflow stage
does not by itself select a local test.

- Whitespace-only changes with no parsing, output or content-contract effect,
  ordinary explanatory text, and changes that do not affect schema semantics
  or constraints need no product/schema tests merely because of their location.
  Check changed text, links or formatting when those are the actual subject.
- Whitespace can affect YAML, code, templates or exact output. Select the checks
  for that real effect; do not assume every whitespace edit is harmless.
- For behavior, contract or dependency changes, use the directly affected
  existing cases or suite. Add tests only for a real new behavior or confirmed
  defect that lacks necessary protection, not to mirror this policy.
- Large integration, E2E, usability, full installation/upgrade matrices and
  high-cost AI evaluations require a clearly affected behavior/integration
  boundary or an explicit user/accepted-acceptance requirement. Select only the
  relevant scenarios, not every model, catalog entry or upgrade path.
- If impact is unclear, investigate the relevant dependency first. Do not
  silently substitute a cheaper claim for required acceptance, mark unknown
  coverage passed, or expand uncertainty into an automatic full matrix.

A brief explanation in the current work record is enough; this decision does
not require a new classification file, tool, ledger or approval ceremony.

When planning hotfix validation or changes to installation, upgrade or reinstall
compatibility, consult the [v0.20.1 hotfix lesson](../lessons/records/hotfix-testing-release-20261019.md)
for observed gaps, timing limits and scenario-selection tradeoffs. Apply the
selection rules above; the lesson's historical trial matrix and improvement
proposals do not define additional gates.

| Stage | Validation choice |
| --- | --- |
| Local development | Only checks justified by the actual change; no mandatory per-edit/per-commit full suite |
| Repair after failure | Identify the cause and rerun the affected cases; expand only for a concrete wider impact |
| Preparing a PR | May run the same default suite once as a local integration check; not a mandatory double-run rule |
| PR integration | Required current-head hosted gate and applicable review; local passes cannot substitute |
| Reports, handoff and closeout | Inspect the changed record and necessary provider facts; no product rerun solely for the stage |

The hosted path filters intentionally remain independent of local semantic
selection. A new selected PR head still needs its actual hosted result, even
when local tests were not needed.

## Reuse and stop conditions

Keep a passing result when no subsequent change affects its claim. Assess the
diff, relevant inputs and dependencies, including environment where it matters.
Do not require a complete hash inventory, transitive resolver, receipt or paired
reports simply to avoid repeating a check. A changed SHA, report, session or
executor is not itself a product test trigger. Attribute old results to their
actual execution; never relabel them as a fresh run.

Retain failures and their disposition. A retry needs a relevant repair, new
information or another concrete reason; do not blindly repeat unchanged work.
Re-plan repeated failures and honor explicitly agreed limits. Missing coverage
stays missing; current provider facts and applicable review remain separately
required. No automatic third-attempt artifact or cost dataset is required.

Keep selected execution inputs stable. For long-running commands, finish the
relevant changes before execution, isolate any writers, bound the command and
timeout, preserve its result and stop on relevant drift. Choose a suitable
direct or delegated surface within authorization; duration alone does not
mandate an external platform, immutable commit, new schema or matrix.
Independent review still uses the fixed commit required by rule 6.
Use available completion events/callbacks for delegated long-running work,
rather than repeated status polling.

## Maintain the effective rule, not a stack of exceptions

When a downstream report prompts a proposed framework change, use the
[feedback criteria](AI-CONTEXT-OWNERSHIP.md#downstream-feedback) to decide
whether a source change is warranted and which resource owns it.
For new or reorganized knowledge, apply the
[placement and package criteria](AI-CONTEXT-OWNERSHIP.md#knowledge-placement-and-package-boundaries).

For an authorized rule change, delete or replace obsolete, duplicate and
contradictory instructions at their owner. Keep one coherent effective body;
do not leave stale operational steps beneath an added priority disclaimer.
Preserve still-valid protections, unrelated custom content and historical records.

If old experience is unnecessary in the current policy, remove it from the
operating text. If retaining it is useful, place it in a clearly marked
`NOT AN EXECUTION TRIGGER / historical context only` section, state its actual
applicability and remove it from current operation navigation. A label alone is
not execution isolation; the effective body and entry links must agree.
Do not broaden this work into rewriting all repository history.

## Delegation and work records

Before delegation, follow the [agent guardrails](../contracts/AGENT-EXECUTION-GUARDRAILS-CONTRACT.md)
for task, model, permissions, isolation and evidence. The project owns these
settings separately from managed packages.
For role execution evidence, consult the [role contract](../contracts/ROLE-EXECUTION-CONTRACT.md).
Its historical formats do not select ordinary procedures.

Use the [workflow gate](WORKFLOW-GATE-POLICY.md) to select the record.
Check changed records only. Follow the [handoff policy](WORKFLOW-HANDOFF-POLICY.md)
when transferring unfinished work.

## CI and publication boundaries

`source-checks.yml` runs on Windows/Python 3.13 with pinned
`tests/requirements.txt` dependencies and the fixed default suites. Optional
loader/platform tests are local selected checks, not native installation
acceptance. Documentation, project-policy, tests-only and workflow-only changes
do not automatically trigger this job under the existing native path filters.

### From draft to integration

Source, formatting, refactoring and .NET knowledge template checks already
test the exact PR head on open, synchronize and reopen, including drafts.
Marking it ready leaves an in-flight run alone. Native tools also check
the event's merge revision for tooling, so keep their Ready trigger.

Before integration, compare the live head, base, applicable paths, effective
workflow and required checks with the run being used. Check the latest
attempt for this PR and head. A change of target branch or an advancing
base can change applicability or tooling without changing the head.

| Observation | Action |
| --- | --- |
| Same effective inputs and an applicable success | Keep that run. Wait for a pending run to finish. |
| Failed, cancelled or timed out | Resolve the cause. For unchanged inputs with a reason to retry, rerun the affected job or run. A rerun uses the original event. |
| Missing, skipped, stale or newly applicable after a base change | Block integration. Resolve conflicts or provider restrictions. Update the head, or reopen the PR when appropriate, to obtain a fresh event against the current base. Verify the new result. |

Recheck paths even if a prior run was green. A title edit, a Ready toggle
or a local pass cannot supply a missing hosted result. See GitHub's
[PR events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)
and [rerun semantics](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs).

Source checks, package snapshots and Draft Release delivery retain their
separate roles. No Actions permission, ruleset, credential, release environment
or publication setting change follows from this policy. Reconcile a provider
rule requiring an absent path-filtered check with its owner; never fabricate
success or silently change protection.

## Historical context — NOT AN EXECUTION TRIGGER

Retained responsibilities include assessment persistence and terminal records,
source customization and policy reconciliation, active legacy CBF/SWF intake
and records, and initialization, upgrade and recovery of previously published
formats. The legacy .NET 100% gate and rule resolver apply only when maintaining
a downstream format or target that selected them. They never apply to this
source repository or its own installation. Preserve U001 and P7 deferrals.
The [redesign override](FRAMEWORK-REDESIGN-EXECUTION-OVERRIDE.md) and fixture
acceleration instructions supply history only. Use a verified compatible
source procedure for a selected obligation. Removed roots and dependent
validators remain unavailable until restored.

The [pre-simplification policy](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/ba28cdbc3d7001dfb101cacba5e8f71406919797/.dev/standards/SOURCE-DEVELOPMENT-POLICY.md)
records earlier cutover dispositions. Legacy aggregate/critical gates, packet,
lease, receipt, closure-resolver and fixture-acceleration procedures are not
ordinary source commands. Do not invoke or restore them from historical mentions.
Only an explicitly selected legacy/native/release obligation chooses its own
compatible revision, authority and verified tools. Unrestored U001/P7 obligations
remain deferred-by-owner or blocked for that operation; this cleanup does not
waive them or alter published assets. Hosted success and downstream adoption
remain separate from those obligations.
