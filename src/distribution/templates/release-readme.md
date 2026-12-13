# AI Collaboration Framework ${label}

Source: `${source_commit}`
Catalog: `${catalog_identity}`
Version: `${release_version}` (${package_classification})

## Install collaboration resources

Use `engine/src/tools/derive-subset.py` with an explicit selection, `catalog`,
its identity and `engine-pin.json`. Then use the pinned engine's
`maintain_framework.py` inspect, plan and apply operations. Python 3.11+ and
PyYAML 6.x are required. Keep work directories outside the target project.
Review removals and conflicts before apply; modified managed files and unknown
collisions must be reconciled. Recover an interrupted operation with its original
engine and journal.

| Available adapter | Version |
| --- | --- |
${adapter_rows}

Select both `claude` and `codex` for both native skill entry trees. Installation
selection is explicit; the ZIP is not an initialized project.

## Upgrade an existing project

Keep the old package, selection, lock and recovery records. Start from the
project's selection and review every protected input and removal in the new
plan. To remove a component, deselect it and review the resulting plan.
Stop affected sessions, tools and external writers before applying it.
Inspect the result and compare project-owned rules, AGENTS.md, CLAUDE.md
and client settings with the versions you intended to keep.

Check `details.sub_agent_policy` on an existing installation even if the
upgrade reports `unchanged`. A difference can be intentional. Use the pinned
`engine/src/tools/manage-sub-agents.py` with `migration-plan` for a read-only
preview. Verify the historical baseline before supplying `baseline_id` for
a custom policy. Adopting a policy requires a separate review and apply.

For a layout receipt conflict, preserve the original plan, completion receipt,
guard and lock. Check the diagnostic and migration history. A renamed project
can have matching receipt hashes and a different root. Do not rewrite or
discard the evidence to make planning succeed.

## Install .NET generation tools

Run `python generation/install-generation.py --project <project-root>`.
It installs the packaged templates, SnippetTool executables and SDK formatting
script into `.ai/tools/dotnet-generation`. Check `generation/generation.json`
for this bundle's exact RIDs, delivery mode and hashes. Three-RID Native AOT
bundles include Windows x64, Linux x64 and Apple silicon. Earlier two-RID
bundles include Windows x64 and Linux x64. See `generation/README.md` for
startup instructions and the matching external snippet data.
No template registration or application generation happens during installation.

`content-hashes.json` and the external release manifest identify the exact bytes.
Verify the ZIP checksum before use. A snapshot is a local/CI build, not a public
release; check GitHub for publication status. Source, build, installation and
application behavior are separate evidence.
