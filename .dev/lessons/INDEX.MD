# Lessons Index

This index owns discovery and lifecycle state for the `LESSON-*` entries in
the [Markdown catalog](#lesson-catalog). The
[lesson-author records](#configured-lesson-author-records) have separate JSON
identities and lifecycle states. See [README.MD](README.MD) for the
non-normative role of both collections.

## Categories

| Path | Code | Scope | Index |
| --- | --- | --- | --- |
| `environment/` | `ENV` | Host, shell, process-environment, and runtime-availability knowledge. | [environment index](environment/INDEX.MD) |
| `validation/` | `VAL` | Validation scheduling, immutable snapshots, timeout orchestration, and evidence integrity. | [validation index](validation/INDEX.MD) |

## Lesson Catalog

| Path | Lesson ID | Lesson | Category | Lifecycle | Origin Evidence | Promotion / Supersession |
| --- | --- | --- | --- | --- | --- | --- |
| `environment/LESSON-ENV-001-wsl-non-interactive-dotnet-path.md` | `LESSON-ENV-001` | [WSL Non-Interactive .NET CLI PATH Availability](environment/LESSON-ENV-001-wsl-non-interactive-dotnet-path.md) | `environment` | `active` | [Issue #163](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/163) and [v0.11 completion report](../workflows/2026-08-09-v0-11-product-boundary-delivery-evidence/reports/completion-report.md) | `none` |
| `validation/LESSON-VAL-001-terminal-validation-immutable-snapshot.md` | `LESSON-VAL-001` | [Terminal Validation Must Use an Immutable Snapshot](validation/LESSON-VAL-001-terminal-validation-immutable-snapshot.md) | `validation` | `active` | [ASM-20260810-005](../assessments/ASM-20260810-005/report.md) | `none` |

Lifecycle changes update this row, the category projection, and the lesson
packet together. Promoted and superseded lessons remain indexed as provenance.

## Configured Lesson-Author Records

With the [project configuration](../../.ai/project/framework.json), the installed
[lesson-author](../../.ai/core/skills/lesson-author/SKILL.md) queries
`records/*.lesson.json`. Each JSON record owns its revision and status.
The [rendering template](../../.ai/core/skills/lesson-author/templates/lesson.md)
formats a record for reading. The hotfix view below identifies its source
revision by the SHA-256 of the linked JSON file.

| Record | Reading view | Status | Evidence / scope |
| --- | --- | --- | --- |
| [lesson-0506f884c87943a9a27ca3ffb5f76dd4](records/lesson-0506f884c87943a9a27ca3ffb5f76dd4.lesson.json) | [Hotfix testing, release timing and context continuity](records/hotfix-testing-release-20261019.md) | `candidate` | v0.20.1 / Issue #467; measured timing, lessons and read-only entrypoint proposals. Non-normative; no rule adoption. |
| [Worktree registration/access recovery](records/lesson-2a0d6ef0b36e48f09278e272108b4a47.lesson.json) | Record only | `candidate` | The 2026-10-17 observation distinguishes checkout creation, app registration and filesystem access. It was tentative and unreproduced. See [Git flow](../TEAM-GIT-FLOW-RULES.MD#worktree-location-and-failed-setup) for the current procedure. |
| [Domain boundaries and skill routing](records/lesson-57c23efe57fa449d9a0ea10f31532887.lesson.json) | Record only | `candidate` | Distinguish initial routing, correction after a challenge and identification of business responsibilities. |
