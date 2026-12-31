# From a product journey to an executable case

This fictional product locks a synthetic account after **five consecutive
failed attempts**. A successful attempt before the threshold clears the
counter. A locked account cannot start a session, even with valid input.
Exactly one lock notification is recorded when the account becomes locked.
The product owner supplies these example rules. Use a disposable fixture
with a controlled clock and isolated notification sink.

The accepted example EX-2 starts clear, fails four times, succeeds, then
fails once and stays unlocked. That observation alone cannot tell us whether
the count fully reset. AC-5 explicitly requires a full reset. S-1 below
extends EX-2 to check that requirement.

## Trace one question across artifacts

| ID | Owner and question | Example destination |
| --- | --- | --- |
| AC-5 | Product. When must the account lock? | `.dev/specs/sign-in.md` |
| J-2 | Product journey. What does the user see and how do they recover? | A short section in AC-5 or `.dev/scenarios/access.md` for a longer journey |
| D-3 | Current design. Which component updates the counter and records the effect? | `.dev/design/sign-in.md` |
| T-5 | Test design. Which steps and independent observations prove AC-5? | Existing test specification or `.dev/testing/scenarios/access.md` |
| F-2 | Fixture. How do two workers get separate clean accounts? | `.dev/testing/data/accounts.md` and `tests/support/fixtures/` |
| E-5 | Executable. Where is the real interaction driven? | `tests/e2e/access/` |
| R-5 | A particular run. Which artifact, assertions and cleanup actually completed? | Controlled run output linked from an acceptance record |
| O-1 | Operations. Who can recover a stranded test namespace? | `.dev/operations/runbooks/test-environment.md` |

The user manual describes the available recovery action. An ADR can explain
why the team chose a consistency mechanism. Neither should hold the test
script, test secrets or a second copy of AC-5.

## Choose the evidence you need

| Case | Arrange and act | Expected evidence and limit |
| --- | --- | --- |
| G-1 Guard | Prepare an already locked account. Submit valid fixture input. | Session denied. Does not exercise the threshold. |
| B-4 Boundary | Prepare four failures. Make one more failed attempt through the service. | Lock and one notification. Earlier attempts were bypassed. |
| E-5 Journey | Start clear. Exercise the same delivered form on the same account five times. | No lock through four. On the fifth observe the specified feedback, denial and one recorded lock effect. |
| S-1 Reset | Start clear. Fail four times, verify a successful sign-in, then make five failures for the same account from a fresh client. | No lock or lock effect through the next four failures. The fifth locks the account and records one effect. |
| C-2 Contention | From four failures release two independent clients with invalid fixture input. Confirm overlap at the contested operation. | For an agreed atomic transition, verify one lock effect, no new session and an allowed pair of responses. Unconfirmed overlap leaves contention unverified. |
| P-1 Load | Use many disposable identities and a stated traffic mix. | Measure time, errors and throughput. A shared already locked account would measure the guard repeatedly. |

For S-1, a faulty implementation might decrement four to three on success.
One further failure would reach four and pass a weak “still unlocked”
check. The second would lock too early. Observe the new threshold, including
the fifth failure, to catch both partial resets and a disabled counter.
Use a fresh client so a sign-out action cannot reset the counter for the test.
Pair this path with a control on a separate clean account. Reproduce the
first four failures, omit the success and switch clients in exactly the
same way. The next failure must lock that account and record one effect.
Otherwise a counter scoped to the client could pass S-1 even if success
never reset the account's history. Keep the clock and other inputs equivalent.

## Case record to adapt

| Field | E-5 design |
| --- | --- |
| Source and risk | AC-5 at the selected revision, J-2. Catches a form that clears the counter or changes account between attempts. |
| Entry and substitutions | Delivered form through service and persistent store. Isolated sink replaces the provider. No real notification delivery claim. |
| Setup | F-2 creates a new account per run, worker and case. Verify clear status, no active session and zero lock events. Record the owned IDs. |
| Action | Use the real controls. Await the completed response after each attempt. Retain the same identity. |
| Independent checks | After each of 1–4 observe refusal without a lock. At 5 check the contracted feedback and one durable lock event. In a fresh client check denial of a session with valid fixture input. Confirm no duplicate event through the agreed completion point. |
| Cleanup | Release case-owned sessions, messages and account even on failure. On timeout preserve sanitized trace and lease for O-1. Verify a parallel account is unchanged. |
| Result | Planned. Attach R-5 with actual target, case count, observations, artifacts, omissions and cleanup after execution. |

A driver that calls only the service can cover B-4. A screenshot of the last
message cannot prove the first four transitions, durable effect or session
denial. Keep evidence for each observation and label any missing one.
