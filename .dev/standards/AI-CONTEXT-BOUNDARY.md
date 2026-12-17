# AI Context Boundary

This policy governs this framework source repository. The owner adopted the
source/project/product separation in Issue #435 on 2026-10-03. The
[source development policy](SOURCE-DEVELOPMENT-POLICY.md) governs execution,
review and integration. Target repositories retain their own placement policy.

## Framework Source Repository Exception

This repository develops the framework and uses an installed copy. Follow an
explicit path and the purpose of the request first. For analysis and changes,
distinguish who benefits, what should change, which tool runs and which
version or files will be verified.

- **Product development.** Unqualified references to the Framework, a skill,
  knowledge or its supporting rules refer to the portable source under `src/`.
  For example, an installed reviewer can inspect a proposed change to
  `src/skills/code-reviewer/`. That review leaves the installed version and
  selection unchanged. Test the proposed version separately.
- **Source governance.** A rule for developing this repository belongs to
  its collaboration entry or the relevant `.dev/` policy. An example from
  this project's installation does not by itself make a downstream requirement.
- **Self-maintenance.** For installation, upgrade, configuration or repair here,
  identify the actual target, installed selection and requested operation.
  If any are unclear, identify the missing facts before writing. Respect the
  installation owner's controls even when a managed path is named explicitly.
  Never hand-edit managed projections. Source edits do not update local
  settings, installed versions or generated entries.

| Path | Owner and purpose |
| --- | --- |
| `src/skills/` | Reusable skill operations, resources and deterministic tools |
| `src/knowledge/` | Reusable cross-technology and selected-profile engineering knowledge |
| `src/sub-agents/` | Reusable bounded roles and their product-owned projections |
| `src/distribution/`, `src/profiles/` | Product packaging and explicit component selection |
| `.ai/core/`, `.agents/skills/`, `.claude/skills/` | Managed installed projections |
| `.ai/project/` | This repository's AI settings, selections and project-maintained resources |
| `.dev/` | Source-project rules, decisions, records, collaboration and evidence |
| `docs/` | Human-facing product instructions, limitations and manuals |
| `releases/` | Source release identity and compatibility/support records |

## Source Resource Closure

Resources needed by an advertised framework capability belong inside `src` and
its component declarations. Declare required cross-package knowledge references.
Do not package source-project standards, provider bindings or execution records
as downstream rules. A reference to target facts must identify caller-selected
inputs; it must not require this project's private document names.

The owner reaffirmed this boundary for Issues #441 and #448 on 2026-10-11:
every downstream package member and required runtime resource must originate in
`src`. Root `tools` serves source-project orchestration and validation, with a
different responsibility from product source. It may invoke product entrypoints
in `src`; a product must not import, copy or resolve runtime resources from root
`tools`, `.dev`, `docs`, tests or other paths outside `src`. Generated identities,
hash manifests and installation metadata describe those source members; they do
not authorize additional product-resource inputs.

Historical source identities may remain inert provenance with a revision/digest
and an explicit historical meaning. They are not files to resolve at runtime,
package members or current authority. Do not infer a working legacy route from
an old filename, installed example, static provider profile or migrated record.

## Project Documentation And Cleanup

Keep source governance, project-specific guides and formal collaboration artifacts
under `.dev`. Daily workflow execution records follow the explicitly selected
external SQLite authority in [workflow storage](WORKFLOW-STORE-POLICY.md);
historical `.dev/workflows/` files retain their provenance. Put product use,
installation and authoring documentation under
`docs`. If a project document contains reusable capability knowledge, prepare
that knowledge in `src` first. Self-installation/upgrade is a separately selected
operation after the product changes are ready; do not hand-edit generated core.

Remove obsolete instructions without independent experience-transfer value.
Preserve useful reasoning, compatibility interpretation and actual support duties
with their owners. Existing `.dev/design`, `.dev/assessments`, `.dev/requirement`,
`.dev/adr` and `.dev/workflows` records are excluded from this cleanup. Do not
batch rewrite their history to resemble current guidance. Git can retrieve a
removed document at the recorded source revision; that does not make it current.

## Tool-Neutral Evidence Boundary

Rule ID: `AICTX-EVIDENCE-001`. The reusable rule owner is the engineering-common
catalog in `src/knowledge/engineering-common/engineering-rule-catalog.yaml`.
This project applies direct tracked evidence and source-policy checks. Graphs
and indexes accelerate discovery; verify their revision and coverage, and use an
explicit tracked-file fallback when stale or incomplete. Empty search results
alone do not prove absence. Record actual commands, exclusions and outcomes.

## Retained Source Duties

Source work authority, release/support, U001 and selected legacy obligations
remain project-owned. Keep existing compatible contracts and record meaning;
removed validators, resolvers and roots remain unavailable. This placement
change does not restore them or establish downstream/native acceptance.
