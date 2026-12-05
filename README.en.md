# AI Collaboration Framework

This repository is the source for a reusable AI collaboration framework. It maintains the product packages and installs a selected version for Codex and Claude work in this repository.

For the separate installation of native .NET templates and snippet tools, see [optional .NET generation tools](docs/installation.md#net-generation) (Traditional Chinese).

## Start here

| Purpose | Path |
| --- | --- |
| Installation, optional knowledge, and per-skill manuals (Traditional Chinese) | [`docs/`](docs/README.md) |
| Agent collaboration rules and current routes | [`AGENTS.md`](AGENTS.md) |
| Source operating policies | [`.dev/standards/`](.dev/standards/INDEX.MD) |
| Editable reusable framework source | [`src/`](src/) |
| Generated package installed here | [`.ai/core/`](.ai/core/) |
| Codex skill entries | [`.agents/skills/README.md`](.agents/skills/README.md) |
| Claude skill entries | [`.claude/skills/README.md`](.claude/skills/README.md) |
| Source policy, workflow records, and release governance | [`.dev/INDEX.md`](.dev/INDEX.md) |

## This repository's installation selection

The current source distribution catalog lists its skills and responsibilities in the [skill catalog](docs/skills/README.md), with Codex and Claude adapters. Optional [`ai-context-init`](src/skills/ai-context-init/SKILL.md) adds evidence-based authoring of a minimum collaboration starting point, including context, collaboration defaults and first-task examples, through the separate `project-initialization` preset. The domain/software architecture split updates four source presets; this source project has installed official GitHub Release `v0.24.0` with 16 skills, including `domain-model-designer` and `software-architect`. Release packages and project installations have separate version identities; the [migration guide](docs/skills/domain-architecture-migration.md) explains selection and upgrade boundaries. Installing the initialization package does not create root documents automatically. `standards-promotion@0.1.1-alpha.1` remains under `src/skills/` for standalone experiments and is excluded from framework release products and installation until its purpose and behavior are separately validated. `software-development-orchestrator` again coordinates development stages; the project selects its workflow record format and location. The authoring package IDs are `adr-author`, `lesson-author` and `pr-author`. This source project's installation selection excludes engineering knowledge packages and experimental `problem-frame-author`, which remains available for explicit source-package selection. The lock records the generated installation identity separately from the source catalog. `.ai/project/installation.json` records the project-owned selection; the managed installer generates `.ai/framework.lock`, `.ai/core/`, and both runtime entry sets. Do not edit generated content directly. Edit product sources under `src/` and update the installation through the source workflow.

Online Workflow Board bridges are available through the separate experimental `workflow-board-experimental` package, omitted from default installation and inactive until explicitly selected. The `workflow-records` core works offline; see the [module and data-flow guide](docs/workflow-module-map.md) for responsibilities and upgrade boundaries.

See the [skill responsibility history](.dev/guides/ai-collaboration-guides/SKILL-RESPONSIBILITY-CHANGES.md) for additions, removals, renames and changed duties.

Installation selection is separate from skill operation settings. `.ai/project/framework.json` explicitly selects project-owned filesystem roots, write_roots and package templates for Lesson and ADR, and leaves the orchestrator `issue_control` empty to use currently available, authorized GitHub tools. Other skill settings remain unselected. Settings express operation choices, not store availability, external-write authorization or runtime acceptance.

RC3 provides an explicit Git-backed breaking reinstall through the pinned engine's `tools/reinstall-framework.py`. It requires exact cleanup and preservation lists, preflights the new installation in an external preview, and verifies retained bytes after installation. Cleanup is non-atomic: the committed Git baseline owns obsolete-file recovery, and the pinned API 2 journal owns the new installation. Read the [reinstall contract](.dev/workflows/2026-09-30-rc3-reinstall/breaking-reinstall.md) and [actual source/MQ trial results](.dev/workflows/2026-09-30-rc3-reinstall/results.md).

## Source and compatibility boundaries

- `src/skills/` and `src/knowledge/` are the editable reusable product sources; this repository selects no engineering knowledge package.
- `.ai/core/`, `.ai/framework.lock`, and runtime entries are installation outputs.
- Legacy compatibility roots have been removed from this source layout. Historical references do not establish current executable tooling.
- `.dev/standards/` owns source policy, Issue authority, U001, and P7 deferrals; `releases/` owns release records and version-support boundaries.
- Initialization, upgrade, and transaction recovery for previously published formats remain source-owned compatibility duties with no current portable or executable legacy route. Historical or exceptional release closeout remains governed by source release policy.

Follow [`AGENTS.md`](AGENTS.md) and the `.dev/standards/` policies it names. The RC3 report records the actual packaging, reinstall and read-back scope. Runtime discovery, application behavior, failure recovery and hosted admission retain their specific S6/P7 verification status. Stable publication and a GitHub Release are separate owner decisions.
