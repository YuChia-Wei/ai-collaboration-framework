# Preserve the test design during implementation

Use the supplied design directly in either scope. Preserve its notation,
case and row IDs, names, source revision or inline reference, status,
requirement or acceptance IDs, level, real subject and controlled dependencies.
Keep setup, isolation, time, permissions, responses and cleanup needs.
Identify an independent source for every expected outcome.

| Supplied design | Preserve in the executable check |
| --- | --- |
| Example or journey | Initial state, actual entry, ordered actions, identities and required observations at each step. |
| Decision table or state model | Each row's conditions, source state, guard, event, expected transition and effects, including rejected or unchanged states. |
| Property | Sourced relation, input domain, preconditions and any known counterexample. A generator or shrinker selects data and cannot define the expected relation. |
| Given-When-Then (GWT) | Given state, When inputs and every Then with its expected-value source for each example row. Keep And/But with the setup, action or outcome they continue. |

For requested or required installed guidance in coordinated work, use the
[knowledge protocol](knowledge.md) and check each selected binding separately.
Choose by the missing detail. A complete supplied design needs no extra reading.

- General case, row or property mapping uses `testing-implementation` in `testing`
  with `member:references/TEST-DESIGN-HANDOFF-CONTRACT.md`.
- For a BDD example, `common-implementation` in `engineering-common` offers
  `member:bdd/automation.md` for connecting the example to a running check
  and `member:references/GWT-TEST-HANDOFF-CONTRACT.md` for individual step
  mappings. Use only the relevant resource, even when both are installed.

Resolve the actual member from its verified row. Local work preserves the
supplied cases and adopted obligations with this skill's own instructions.
A link in a technology standard cannot grant a coordinated read. If the
target requires that specific read, report the gap without changing scope.

Keep unknowns and conflicting sources explicit.
Carry the concrete fault caught, state and side effects after refusal and
what remains unproved. Preserve entry identity and timing. A direct HTTP call
cannot demonstrate form submission, nor a mocked store an actual transaction.
When testing preservation, include prior data whose loss would be visible.
Keep any predicted mutation failure separate from an observed test result.
Use a local case ID when no source ID exists. Do not invent acceptance criteria.

Use a shared implementation for equivalent example rows only when stable row
identities and assertion responsibilities remain traceable. Split materially
different setup/actions/outcomes. An expectation comes from the source contract
or explicit example, not the production algorithm being tested.

Implement the real primary action and assertions against its observable result.
Follow step/helper calls to confirm they execute it. Do not substitute a mock
for the subject, silently drop outcomes, weaken exceptions, narrow data or
change the selected evidence level. A mock of a dependency does not establish
its real integration semantics.

Return a compact mapping in the normal result or authorized target artifact.
Use the design's own terms.

| Case, row or property | Source / AC | Test file and identifier | Action, observations and assertions | Execution evidence / status |
| --- | --- | --- | --- | --- |
| Actual stable identities | Actual source binding | Actual implemented location | Steps and assertions covering each outcome | Actual command/result or explicitly not run |

One assertion may prove equivalent outcomes with an explanation.
Distinct outcomes require appropriate assertions. Helper names, assertion
counts, GWT comments, compilation and a green run are individually insufficient
to establish fidelity.

Keep implementation, review and execution separate. Record exact selected
command, subject and environment, discovered/executed tests and case results
where available. Zero discovered tests or missing selected results
cannot prove execution. Preserve failed, skipped, blocked and deferred cases.
Fixture execution demonstrates only that fixture.

Design does not authorize code or execution. Reuse existing authority when it
already covers both; do not demand duplicate approval or a new design stage.
Unresolved behavior returns to its owner. If independent review is required,
the implementation owner supplies evidence and cannot label its self-check as
that review.
