# CLI Execution Routing Contract

Apply this contract when the selected CLI operation crosses an execution
boundary or uses or changes a saved CLI route. Examples include switching
from the host to WSL or a container, changing sandbox or network access,
or using different privileges or credentials. An ordinary local command
within the approved surface needs no routing declaration. Its normal
permissions and validation requirements still apply.

The owning policy chooses between a connector, CLI, CI and other execution
surfaces. A local binding can describe a permitted CLI route only.

## Authority Order

1. Determine what system, enterprise, runtime, sandbox and credential
   restrictions permit. Exclude prohibited routes even if requested.
2. Within those limits, follow user instructions and explicit approvals.
   Stop if the requested route is unavailable and no alternative is authorized.
3. Apply this contract and schema to eligible candidates. An optional local
   binding can order them but cannot grant access.
4. Verify readiness now. Record what actually ran and its outcome separately
   from configuration and readiness.

## Tracked And Local Boundaries

- Git tracks this contract, the schema, validators, agent guidance, and the
  `/.dev/ai-context/local/` ignore rule.
- Concrete host, distro, executable, shell, container, sandbox, and other
  personal CLI route values belong only in the ignored local binding.
- The local binding may exist inside the repository working directory, but it
  must be ignored and untracked before it is read as authoritative local input
  or written after consent.
- Never copy the local binding into a template, package, provenance record,
  workflow, assessment, tracked target policy, or execution receipt.
- The local binding is data only. It must not contain tokens, passwords,
  secrets, credential values, sessions, usernames, private endpoints, or raw
  approval messages.

## Route Resolution

Each operation in scope declares a stable `operation_id`, required `capability_id`,
and an ordered list of CLI route candidates. For each candidate:

1. confirm the surface and selector are permitted by higher-priority policy;
2. validate fresh readiness and any required approval;
3. execute the exact selected command route;
4. record actual execution separately from the local binding;
5. use fallback only for a schema-allowed condition.

Never silently change executable, shell, distro, container, credential
boundary, network boundary, sandbox boundary, privilege, or working directory.
A `disallowed` route is terminal and cannot trigger fallback. Do not retry the
same blocked route until a material environment fact has changed.

## Post-Recovery Persistence

When a CLI route fails and bounded diagnosis finds a different CLI route that
successfully completes the requested operation:

1. verify the requested operation succeeded;
2. determine whether the successful route is stable and reusable;
3. before asking for approval, disclose:
   - the operation and capability;
   - the exact ignored local path;
   - the fields to be stored;
   - whether the write creates, merges, or replaces a binding;
   - that secret and credential values are excluded;
4. ask the user whether to preserve these minimal facts locally;
5. write nothing when the user declines or does not answer;
6. after explicit approval, prove the exact path is ignored and untracked,
   write only the approved minimal data, and read it back;
7. verify the saved route against current restrictions and readiness on later
   use.

If a saved route later fails and another route succeeds, ask again before
updating it. Do not offer to persist a one-off workaround that is not safe to
reuse.

## Portable Versus Local Values

The portable schema defines CLI surfaces, selectors, requirement vocabulary,
fallback conditions, consent state, and validation behavior. It intentionally
contains no populated host route. A WSL distribution name, executable path,
shell, container identity, or sandbox choice is valid only in an ignored local
record created after consent. Connector names, CI runners, task profiles, and
external-task selectors are outside this schema.

The local file is per clone. Removing it restores unconfigured route behavior.
Initialization may ensure the ignore rule and agent guidance exist, but it must
not create the local file. Upgrade must preserve the ignored file without
reading, packaging, overwriting, or migrating its personal values implicitly.

## Fail-Closed Conditions

Report `owner-decision-required`, `blocked-by-environment`, `disallowed`, or
`unavailable` and stop when any of these applies:

- no route is permitted;
- the local path is tracked, staged, not ignored, or crosses a symlink boundary;
- the local record is malformed, ambiguous, stale, or contains a forbidden field;
- persistence lacks explicit user consent;
- fallback would change a protected boundary without authorization;
- the same failed route would be retried without a material change.

## Canonical Schema And Validation

- Schema: `.dev/contracts/cli-execution-routing.schema.yaml`
- Local path: `.dev/ai-context/local/cli-execution-routing.yaml`
- Ignore rule: `/.dev/ai-context/local/`
- Retained legacy validator: `.ai/scripts/validate-ai-context.py` (unavailable in the current source layout).

When using the compatible legacy package, the validator checks the portable
contract and any present local record. Its path is not a current executable route.
A missing local record is valid and means that no personal execution route has
been preserved.
