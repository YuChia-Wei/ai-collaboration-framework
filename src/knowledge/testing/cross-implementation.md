# Cross-implementation checks

A common driver can exercise a public contract against independent targets.
Keep format conversion and launch details in each adapter. Keep inputs,
expected results, comparison rules and the logical operation history in a
shared case. Two implementations can agree on the same defect. Evaluate
each independently before comparing them.

## Prove which target ran

1. Declare a target ID, launch or connection recipe, artifact revision,
   storage identity and required capabilities. Validate the complete
   selection before launch. A missing required value, unknown target or
   unused option must be visible. Do not silently substitute a default.
2. Observe a distinguishing property at the serving boundary, such as a
   reported build identifier tied to the actual process and endpoint.
   Match it to the requested artifact. An echoed argument or a driver
   label cannot distinguish two launches of the same implementation.
3. Use a clean, isolated data space for each implementation and run.
   On restart, reopen the same data space with the same chosen artifact
   in a fresh process or session as claimed. Verify the serving target
   again and correlate a persisted sentinel. A new empty store or a
   surviving old server invalidates the recovery claim.
4. Report requested, observed and unsupported capabilities per case. A
   target-specific schema test stays separate. Mark an unverified target
   as unproven even if the functional assertions happen to agree.

## Compare by contract

| Value | Independent check | Defect a loose comparison misses |
| --- | --- | --- |
| Fixed decision, count, exact text or ordered sequence | Compare exact values, order and multiplicity where specified. Preserve absent versus explicit empty or null if meaningful. | Sorting or discarding duplicates can hide a reordered or repeated event. |
| Generated identity or time | Bind each logical identity to its observed value within this run. Check required uniqueness, reuse, order or allowed interval. | Removing all IDs hides a receipt attached to the wrong record. |
| Legal concurrent winner | List valid histories and couple every later assertion to one history. | Accepting each field independently permits impossible combinations. |
| Opaque cursor | Feed the actual token back to the same target with unchanged query and scope. Check the next results and termination. | Equal token shapes can conceal skipped data. Different token bytes can be valid. |

For a stable ordered result `1,2,3,4,5` and a specified page size of two,
expect `[1,2]`, `[3,4]`, `[5]` and the contract's end signal. Bound the loop
and reject cycles. A second page `[2,4]` repeats 2 and loses 3. Checking
only the count, or only that a cursor exists, would pass it. Test changed
filters, concurrent inserts or token expiry only against their own contracts.

## Worked history with two legal winners

Example contract for a synthetic loan. An extension with the current revision
advances the due date and revision once. A stale revision records a refusal
with the revision it observed. The system stores both decisions by request ID.
Replaying the same request returns its original decision. Use a fixed calendar
and compare full dates within the same January.

- Start with loan L due January 10 at revision 1. Verify the initial read.
- Release A (+7 days) and B (+14 days) together from independent clients,
  both expecting revision 1. They share L and have distinct request IDs.
  Record arrival and completion. A sequential fallback can test stale
  input but cannot establish contention.
- Wait for both A and B to finish. Check the two replies against the same
  legal history below. This puts the refusal before C can advance the loan.
- Submit C (+1 day, expecting revision 2) once. Simulate losing its reply
  **after** the store acknowledges the commit. Before retrying C, reopen
  the store and query the original decisions for A, B and C.

| Legal history | Stored A | Stored B | Stored C and current L |
| --- | --- | --- | --- |
| A wins | Applied, Jan 17, rev 2 | Refused, saw rev 2 | Applied, Jan 18, rev 3 |
| B wins | Refused, saw rev 2 | Applied, Jan 24, rev 2 | Applied, Jan 25, rev 3 |

Check the winner's original rev 2 receipt, the loser's original refusal,
C's rev 3 result, the current loan and effect counts. Then replay the
same requests and verify unchanged receipts and no extra write or effect.
A refusal recomputed at rev 3, two reported winners, a missing C repaired
only by retry or a date from the other history fails the case. Different
winners in different runs can both pass.

Query a never-issued ID for a successful “no decision” result. Separately
make the reader unavailable and require an explicit read error. An unavailable
reader cannot establish absence or justify a blind retry. Treat an incomplete
observation as unknown. Keep the original identity through recovery.

## Label the failure actually induced

| Intervention | What to inspect |
| --- | --- |
| Caller loses a reply after a confirmed commit | Reopen and query before retry. Prove deduplication and decision recovery. |
| Operation interrupted before publication | Identify the exact reached boundary. Check visibility, partial artifacts and subsequent recovery. |
| Worker process terminated while writing | Confirm termination, storage identity and fresh observer. Inspect accepted atomic outcomes and retained effects. |
| Machine or storage failure | Requires its own authorized fault model, durability assumptions and observations. |

Saving a normal shutdown snapshot or trapping an exception inside the same
process cannot demonstrate process-loss recovery. Record the actual fault
point, synchronization method, timeouts and any path the injector bypassed.
