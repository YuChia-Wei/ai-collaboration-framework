# Team policy operations

Use Python 3.11+ (3.x), Git for repository operations and the installed
`tools/policy.py`. All inputs are explicit. Run in the target Git worktree root.
Use the trusted package and team policy from the protected base for untrusted
changes. Verify installed bytes against the selected lock and distribution before
execution. An incoming change must not select its own evaluator or relax CI.
The tool reads data, never runs providers, scripts, hooks or downloads.

## Inspect and adopt

1. Run `python -I -B <package>/tools/policy.py inspect`. Compare returned
   defaults with existing team rules. No policy path means an inactive offer.
   Missing tool means unselected or unavailable according to installation and
   target selection. Neither permits bypassing a required target check.
2. Only on adoption, save a reviewed team file (for example
   `.ai/project/engineering-policy.json`) containing `{"decision":"adopted","pin":PIN}`
   with PIN replaced by the exact returned version and raw defaults SHA-256
   object. Link that decision, scope, enforcement and invocation from the
   target entry. Add `legacy_history_tip` for existing history, using the
   full commit ID at adoption on the target branch. Never move it to hide a failure.
   Alternatively preserve team rules with `{"decision":"declined"}`. A decline
   remains inactive across updates. No automatic writes or fallback discovery.
3. Optional `overrides` replaces only named top-level defaults. Use `types`
   (nonempty identifiers), `body` (`always` or `workflow`), `ai` (`required` or
   `when-declared`), `entries` (literal required repository files in every new
   tree), and/or `capabilities` below. Keep paths portable, never store credentials,
   machine inventories or personal preferences here. Keep existing knowledge
   bindings and protected inputs independent. Resolve overlapping mandates with
   the team before using this tool. It cannot interpret arbitrary local policy.
4. Run `inspect --policy FILE` again. Compare the effective values, overridden
   keys and team digest with the reviewed input. Pin drift returns conflict.
   Compare prior defaults, overrides and incoming defaults, then explicitly
   repin or restore the earlier matched package. Unknown fields, duplicates and
   malformed decisions stop the operation. A missing explicit path is an error.

## Check messages and committed trees

Use `check --policy FILE` with exactly one of `--message-file FILE` (full UTF-8
message before commit), `--commit REV` or `--range BASE..HEAD` (nonempty
ancestral range, all introduced commits including merged sides). In CI fetch
complete history, pin both endpoints and retain each result. Prefer immutable IDs.
An adoption tip must be reachable from the selected head. Its ancestors are
reported as pre-adoption, never rewritten or credited as checked. Message files
always use the new grammar. Time never selects exemptions.

Use `feat(#12,#34): describe behavior` with actual issues, otherwise
`fix(parser): reject duplicate keys`. Pass `--issues '#12,#34'` or `--no-issue`
for known applicability. Use a blank line after the title. For a workflow pass
`--workflow ID` and provide separate Why, What, Validation and Workflow headings
(each ending in a colon) with content on following lines, including the exact ID
on its own line or bullet. `body: always` requires the first three even for direct
work. For an assessment pass `--assessment ID` and put `Assessment-Id: ID` in
the final trailer block. Use per-commit inputs when applicability differs.

Declare AI contributions with `--ai`. End with distinct
`Co-Authored-By: Runtime (model, effort) <noreply@provider>` lines for the
primary implementer and material coauthors. Mark delegated work with a
` Sub-Agent` suffix on the runtime. Identify material external contributions by
actual source and approved attribution. Keep advice-only consultation out of
coauthor trailers. Conventional human credit (`Co-Authored-By: Name <mail>`,
without a model tuple) can precede AI signatures and never fulfills `--ai`. Without
verifiable identity, report the gap and stop where required. Never invent an
effort or silently relabel an actor. Verify identity, issue relevance, validation
claims and contribution roles separately. The parser checks syntax only.

Tree checks cover literal ProjectReference includes in csproj, sln and slnx
project entries, direct `node relative/file.mjs` package scripts (including
simple `&&`, `||` or `;` lists) and explicit
entries. They check regular files in each Git tree, including unchanged
manifests when a referenced file disappears. Review dynamic paths, shell chains,
MSBuild conditions, generated files, imports and other formats separately.
Use the team's native build and tests on clean milestones and integrated HEAD.

## Resolve one operation

An example team override for semantic rename is

```json
{"capabilities":{"rename":{"mode":"required","providers":[{"id":"ide","version":"1"},{"id":"sdk","version":"2"}]}}}
```

Each operation names an ordered allowlist of equivalent provider contracts by
ID and exact version. Versions describe the selected operation contract.
`required` blocks that operation without a match. Use a `preferred` match first,
otherwise document a permitted alternative. `optional` is discretionary.
`disabled` requires an empty list and forbids that route. An unselected operation
has no default provider. A personal preference may only reorder approved matches.

Run `resolve --policy FILE --operation rename --solution App.slnx --run NONCE
--observations FILE` with a fresh run ID. Name an existing, direct solution
file relative to the repository, with exact spelling and no linked path or
parent traversal. Supply `--prefer ID` per invocation
from local, untracked preferences. CI must pass `--ci` and ignores preferences.
Capture the actual provider's repository, solution, revision, SDK compatibility,
index coverage including unsaved changes, exact support and authorization anew.
Reject a different workspace. Bind a transient observation to that probe, e.g.

```json
{"root":"<absolute current worktree>","head":"<full HEAD>","solution":"App.slnx","run":"<fresh nonce>","operation":"rename","providers":{"sdk":{"version":"2","permitted":true,"fresh":true,"supported":true}}}
```

These are caller attestations, not automatic probes. Never copy a positive
result across hosts, worktrees, edits or sessions. Missing or stale evidence
cannot establish support. Recheck before use. Keep required builds independent.
The JSON status and per-provider gaps distinguish eligibility from execution.
Exit 1 signals failed checks, conflict or a blocked operation, 2 invalid input or
runtime error. Exit 0 also covers inspected, inactive, pre-adoption or unavailable
optional results. Always read status and limits before claiming coverage.
