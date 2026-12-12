# Source AI Context Ownership

This document assigns owners in this source repository. The
[context boundary](AI-CONTEXT-BOUNDARY.md) governs source/project/product placement;
[SOURCE-DEVELOPMENT-POLICY.md](SOURCE-DEVELOPMENT-POLICY.md) governs execution.

## Current Owners

- `src/skills`, `src/knowledge` and `src/sub-agents` own editable reusable product.
  Component metadata and `src/distribution/manifest.yaml` declare package members.
- `.ai/core` and runtime entries are managed installation outputs. The installer
  owns generated state; `.ai/project` holds this project's AI settings, selections and resources.
- `.dev/standards` and `.dev/contracts` own this source project's governance and
  selected compatibility duties, not consumers' engineering semantics.
- `docs` owns human product manuals; `.dev/guides` explains this project's work.
- Decisions, evidence and records keep their project-selected owners. Installation
  does not adopt rules, execute a role, authorize a change or prove acceptance.

Reusable semantic identity and strength are defined in
`src/knowledge/engineering-common/references/ENGINEERING-IDENTITY-CONTRACT.md`
and `CONTEXT-RESOURCE-OWNERSHIP.md`, with technology selections in the same
source package. Do not make a consumer depend on this project policy.

## Downstream feedback

When evaluating feedback for this repository, identify the decision or failure
it would change. Compare the current source with the relevant release,
target selection and actual use where available. Check whether adoption or
discovery explains the gap before adding content.
Do not add a second copy of an existing rule to work around it.

| What does the evidence support? | Where should it go? |
| --- | --- |
| Existing guidance was absent, outdated or missed in the target | Address the version, selection or discovery gap with its owner. Preserve deliberate opt-outs. |
| A product choice, such as whether a backdrop dismisses a dialog | Leave it with the target. A reusable question may cover both choices. |
| A practice specific to maintaining this framework | Update the applicable source policy or guide in `.dev`. |
| A decision shared by consumers of an existing operation | Amend its skill contract if the operation changes. Keep reusable reasoning in the narrowest relevant knowledge topic. |
| A convention a team may choose, such as approving visual baselines | Offer it with explicit applicability, trade-offs and an adoption owner. Preserve local overrides and opt-outs. |
| A tool, framework or version-specific technique | Provide a scoped example with prerequisites, supported claim and limitations. Keep provider commands out of common rules. |
| A separately requested outcome with distinct inputs, judgments, outputs and stopping conditions | Evaluate an independent skill against extending the existing operation. Account for handoff and maintenance costs. |
| A single observation with an unresolved cause or benefit | Retain the observation and uncertainty when useful. Identify what would change the decision before generalizing. |

Apply this table to individual claims. A confirmed defect in existing behavior
can warrant a direct fix from one reproducer. A team's workaround does not
automatically belong in `src`. Use the existing work item or review for the
reasoning when needed. No additional intake form, fixed sample count or
universal score is required.

### Keeping knowledge small

Keep the trigger, consequential choice, failure it prevents and a way to
check the outcome. Link to a stable primary source for general background.
Keep a worked counterexample where omission can change the decision. Treat
assumptions about a model's prior knowledge as hypotheses. Preserve material
constraints even if a model usually infers them.

Prefer one semantic owner and task-specific links. Split a package when its
consumers can select it independently and its dependencies, maintenance owner
and verification justify the extra boundary. A new chapter alone needs no
package. On revision, consolidate duplication at the owner, check affected
entry paths and retire obsolete advice. If claiming a behavioral or cost
improvement, compare the same cases and acceptance evidence under comparable
conditions and disclose missed defects and missing measurements.

## Compatible Legacy Registry

`AI-CONTEXT-OWNERSHIP.yaml` retains legacy identity classification and governance
term routing for interpreting historical and explicitly selected published-format
records. Its `.ai/assets` paths are absent from this source tree. It is not the
current product manifest or an executable ordinary-source resolver. A legacy
operation needs its compatible revision, policy and actual available tools.

Keep stable IDs and subject-qualified state: repository integration, workflow
completion, assessment finality, source validation, publication and downstream
adoption are separate facts. Historical wording and provenance remain history;
a project registry does not become portable authority through packaging.
