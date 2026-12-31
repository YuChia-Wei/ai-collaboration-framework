# AGENTS.md

[Traditional Chinese](AGENTS.zh-TW.md)

This is the canonical collaboration guide for the AI Collaboration Framework
source repository. For ordinary development, read the
[source development policy](.dev/standards/SOURCE-DEVELOPMENT-POLICY.md).
It owns validation, review, PR checks and rule maintenance.

## Scope and authority

- Within system and runtime limits, follow the user and explicit approvals,
  then the deepest applicable `AGENTS.*`, this guide and other general documents.
- For product work, use the editable resources in `src/`. This project's own
  policies and records live in `.dev/`. For self-installation, identify the
  installed target explicitly. Using a skill does not authorize changing it.
- Make the smallest coherent change that meets the agreed outcome. Preserve
  unrelated work. Treat implementation, commit, push, PR, merge, Issue and
  Project changes, tag, release, publication, credential use and target
  upgrade as separate actions unless authorized together.
- Before writing, stop the affected action if authority is missing or
  conflicting, scope would expand, target facts are unresolved, the fixed
  subject changed, required evidence is unavailable or an owner decision is
  needed. Repair ordinary in-scope implementation, test and CI failures.

## Load context as needed

1. Start with the request, Git and worktree state, this guide and named
   artifacts or Issues. Choose the owning policy or skill for the current step.
2. Read its actual entry and follow applicable references. Expand only for
   the current decision, phase, file type, finding, provider or boundary.
   Do not preload the README, indexes, standards, references or history.
   Limit searches in `src/`, `tests/`, `.dev/workflows/` and `.dev/assessments/`
   to the requested scope.
3. Verify material conclusions with tracked sources, validated records,
   project checks or fresh provider reads. Check graph revision and coverage
   before relying on discovery. Reindex or use an explicit tracked-file
   fallback for missing or stale data. Empty searches cannot prove absence.

## Task routing

Check [installed selections](.ai/project/installation.json) and verify the
actual entry before use. Use the original ID in `.agents/skills/<id>/SKILL.md`
for Codex or `.claude/skills/<id>/SKILL.md` for Claude. Load full product
sources only for metadata, maintenance or discrepancies. The
[product catalog](docs/skills/README.md) includes optional packages.
Never edit generated entries or managed `.ai/core/` files by hand.

| Need | Skill |
| --- | --- |
| Assess or compare AI context | `ai-context-auditor` |
| Maintain AI context and its rules | `ai-context-governance` |
| Explore or model a domain | `domain-model-designer` |
| Design software architecture | `software-architect` |
| Requirements, specifications or compliance | `requirement-author`, `spec-author`, `spec-compliance-validator` |
| Test design, review or diagnosis | `test-designer`, `code-reviewer`, `diagnostic-analyst` |
| Implement a code change | `code-implementer` when installed. On the earlier selection use `local-change-implementer` for a bounded operation and `slice-implementer` for coordinated work. |
| Decisions, lessons or pull requests | `adr-author`, `lesson-author`, `pr-author` |
| Coordinate connected development stages | `software-development-orchestrator` |

- For code review read the installed entry and only applicable route and
  finding references. For test execution resolve project commands directly.
- Before Issue operations read `skills.software-development-orchestrator.issue_control`
  in [.ai/project/framework.json](.ai/project/framework.json). An empty string
  permits available authorized tools under source GitHub policy. Require any
  explicitly selected route and preserve existing external references.
- Before delegating, follow the [agent guardrails](.dev/contracts/AGENT-EXECUTION-GUARDRAILS-CONTRACT.md).
  Resolve registered roles and task-specific model settings there. Keep one
  tracked writer per worktree and independent review read-only.

## Workflow and change control

- Use a dedicated branch before material edits. For source-of-truth, AI
  context, routing, wrappers, multi-stage or cross-session work, apply the
  [workflow gate](.dev/standards/WORKFLOW-GATE-POLICY.md). Small bounded work
  may stay direct. Use [assessment policy](.dev/standards/ASSESSMENT-ARTIFACT-POLICY.md)
  for a retained read-only report.
- In workflow mode follow [Git flow](.dev/TEAM-GIT-FLOW-RULES.MD),
  [workflow artifacts](.dev/standards/WORKFLOW-ARTIFACT-POLICY.md) and
  [native storage](.dev/standards/WORKFLOW-STORE-POLICY.md). For cross-session
  transfer use the [handoff policy](.dev/standards/WORKFLOW-HANDOFF-POLICY.md).
- Follow [public content rules](.dev/standards/PUBLIC-REQUIREMENT-CONTENT-POLICY.md)
  for Issues, Epics, Features, Stories, PRs, comments and reviews. Keep
  execution authorization and handoff out of those channels.
- Before committing validate the complete message from a file under the
  [commit policy](.dev/standards/GIT-COMMIT-POLICY.md).

## Execution and evidence

- Prefer deterministic tools for inventories, paths, hashes, schemas, Git
  identity, builds, tests and receipts. Prefer permitted IDE MCP refactoring
  when applicable. Never assign PowerShell automatic or reserved variables,
  regardless of case.
- For cross-boundary CLI execution or a saved route, read the
  [CLI routing contract](.dev/contracts/CLI-EXECUTION-ROUTING-CONTRACT.md).
  Never silently switch models, providers, execution surfaces, credentials
  or permissions. Never persist a route without explicit consent.
- Apply source policy to the actual diff before testing. Consult
  [evidence guidance](.dev/contracts/VALIDATION-EVIDENCE-LIFECYCLE-CONTRACT.md)
  only when interpreting earlier results. Report actual outcomes and limits.
  Keep source, installed, runtime and provider facts separate. Configuration,
  history and merge dates cannot prove invocation, CI success or acceptance.

## Resource ownership

- All downstream package members and runtime resources must originate in
  `src/`. Include required resources or declare knowledge dependencies.
  Root `tools/` serves source orchestration and validation only.
- Keep product manuals in `docs/` and project guidance in `.dev/guides/`.
  For context placement or language changes consult the applicable
  [boundary](.dev/standards/AI-CONTEXT-BOUNDARY.md) and
  [language policy](.dev/standards/AI-CONTEXT-LANGUAGE-POLICY.md).
  Preserve project history. Keep `AGENTS.zh-TW.md` structurally and normatively
  aligned with `AGENTS.md`. `CLAUDE.md` imports the English original.
- Only for explicitly selected legacy work consult
  [retained duties](.dev/standards/SOURCE-DEVELOPMENT-POLICY.md#historical-context--not-an-execution-trigger).
  Stop without a verified compatible procedure. For exceptional release
  closeout use `releases/` and [source release policy](.dev/standards/AI-CONTEXT-SOURCE-RELEASE-POLICY.md).
