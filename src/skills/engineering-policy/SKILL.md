---
name: engineering-policy
description: Inspect optional team engineering defaults, check Git messages and committed references, or resolve eligible providers for one operation. Read-only, with explicit target inputs.
---

# Engineering policy

Use [the CLI contract](references/operations.md) for `inspect`, `check` or
`resolve`. Run `python -I -B <package>/tools/policy.py` from the selected
target root. Confirm package integrity through the target's trusted installation
before executing it. This package never writes settings, hooks or source.

An offer is inactive. Follow existing team rules and keep opt-outs. Report
unavailable required checks without silently substituting another validator.
A provider match, valid message or present path proves neither execution nor
semantic correctness. Confirm evidence against the actual task.
