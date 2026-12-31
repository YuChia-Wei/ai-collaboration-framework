---
name: code-implementer
description: Implement a bounded code change, bug fix, refactor or executable test. Handle a local operation and its direct callers or coordinate one accepted behavior across components. Reassess scope when a contract or responsibility changes.
---

# Code Implementer

Use `implement` for authorized edits and their verification. Start with
[the implementation method](references/implement.md). Infer the scope from
the goal and affected contracts. The caller need not pick a mode.

- **Local** covers one technical operation, direct callers and immediate
  tests within unchanged public and architectural boundaries.
- **Coordinated** covers one behavior, refactor or test slice. Select just
  the applicable command, query, reactor or generic reference.

Carry accepted behavior, decisions, authority, allowed paths, non-goals and
evidence across scope changes. Resolve gaps before the affected edit.
Keep local steps inside the same task. Several independent outcomes need
sequencing. Test design, diagnosis or review alone grants no edit authority.

This instruction package needs a permitted target editor and the target's
tools for selected checks. It requires no other skill, knowledge package,
configuration or record store. Choosing an analyzer alone does not request
installed knowledge. Apply the method's access checks before using it.
Distinguish actual edits, test results, review and remaining acceptance.
