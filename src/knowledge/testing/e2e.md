# End-to-end tests

## Start with the claim

Write one sentence that can fail. For example, “After the clerk confirms a
transfer, the recipient sees the new balance after signing in again.” Name
the entry, the last observable effect, the actors and the applicable contract.
Choose the least expensive boundary that still observes the risk.

| Claim | Required path | A narrower result still worth keeping |
| --- | --- | --- |
| The balance rule rejects an invalid amount | Exercise the rule with an independent expected value | A rule test says nothing about input parsing. |
| Retrying a transfer leaves one durable transfer | Submit twice with the same request identity through the real service. Compare both receipts with one durable transfer and the exact balance changes from a fresh session. | One successful submission leaves replay untested. |
| A clerk can submit the form and the recipient can see the result | Use the delivered interaction, actual routing and independent recipient view | An API call checks the API path. |
| A provider received a notification | Correlate the request with an observable receipt at the agreed provider boundary | A simulated receipt proves the client path up to the double. |

State which endpoints are real, simulated, bypassed, or unknown. Label the
result by its actual boundary. Keep one representative journey when it covers
wiring or interaction risks. Put input permutations at the layer that can
distinguish them. A broad run may still miss a rare state transition.

## Design a reproducible journey

1. Bind a stable case ID to a specification revision, user goal and failure
   it would catch. Link the present design only for how to reach the behavior.
   Derive expected outcomes from accepted rules, independent examples or
   invariants. A second call to the implementation under test is a weak oracle.
2. Describe the required initial state and how to reach it. Identify the
   actor, permissions, time, locale, fixtures, isolated namespace, dependencies,
   version and reset owner. Prove the actual target is ready for this run.
   An environment name alone is insufficient.
3. Exercise the real entry. Give controls stable user-facing names or supported
   test IDs. Record meaningful inputs and each operation that establishes
   history. Never inject the desired final state to test how it arises.
4. Wait for a specific, correlated observation with a bounded deadline.
   Capture the last state and time on failure. A fixed delay cannot show
   which operation completed. Record a retry as another attempt and keep
   the original failure. Repeating a write can change the result.
5. Assert the expected visible outcome, relevant lasting effect and prohibited
   effects. Use a fresh observer for persistence. For asynchronous absence,
   specify the completion boundary or observation window. A missing signal
   with a broken observer is inconclusive.
6. Collect the minimum sanitized evidence before teardown. Release only owned
   resources on success, failure and timeout. Record residual state and the
   recovery owner if cleanup cannot complete.

## UI evidence has a scope

- A screenshot can show clipping at a given size, scale, theme and locale.
  Link the accepted visual reference and version. A design token or mock-up
  describes intent. Neither a still image nor a component render proves focus,
  keyboard operation, input composition, assistive output or persistence.
- For a text field, distinguish typing through the delivered control from
  directly setting its model. If composition matters, observe pre-edit,
  commit and cancel on the claimed input system. Report simulated events,
  real device coverage and unsupported platforms separately.
- For a delayed search, issue request A, then B. Complete B first, then A.
  Check that B stays visible and actionable. Repeat after closing and
  reopening the view with the same displayed key. Retain the old instance
  in one case so a lifetime check alone cannot hide a stale update.
- For accessibility, exercise the selected input path and inspect roles,
  names, states, focus order and recovery from validation. A tree inspection
  alone does not establish the experience with a particular assistive tool.

## Keep evidence separate from the plan

Record the case and script revision, requested and observed target, build
identity, environment, fixture version and seed, substitutions, command or
manual steps, times, discovered/executed/skipped cases, assertions, observed
effects, cleanup and restricted artifact links. Distinguish passed, failed,
blocked, skipped and unexecuted claims. Check that the intended test ran,
including after a filter or adapter change. Zero discovered tests, a compiled
driver, an unreachable observer and an old report cannot establish a pass.

If a defect escaped, identify the first unobserved boundary. Keep a minimal
regression that fails for that defect. Add a broad journey only when the
narrow check leaves the original risk unobserved.
