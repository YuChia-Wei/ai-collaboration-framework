# Connect a behavior example to an automated check

Use this when designing, implementing or reviewing the connection between
an agreed example and a running system. A proposed mapping is useful before
implementation. It cannot establish that a check ran. Read only the part
needed for the current task. The target owns commands and execution authority.

## Follow one example through the check

Take the agreed example in its existing form. A table row can be automated
directly. For named steps, the optional [GWT handoff](gwt-test-handoff.md)
covers each step and its continuations. Verify access to that
resource separately. A complete example needs no second design document.

Suppose another member's reservation prevents renewal of loan L7 and the
due date must stay 20 October. Trace scenario S-R1-01 through the code.

| What the example says | What to follow | A misleading green result |
| --- | --- | --- |
| Ben reserved the item borrowed by Ada. | The setup binds distinct members, the same loan and an initial due date. | Both names resolve to the borrower or a previous scenario left the reservation behind. |
| Ada requests renewal. | The action calls the selected renewal entry for L7. | A step returns a prepared refusal without calling the subject. |
| Renewal is refused. | The check inspects the actual refusal and its contractual meaning. | Any exception counts, including a broken fixture. |
| The due date stays unchanged. | Read the relevant state after refusal and compare it to the agreed date. | The step checks the input object or an earlier snapshot even though the stored date changed. |

Keep the real subject and each required outcome. If the example concerns
the rule alone, checking the domain object may suffice. If the claim concerns
persisted state, verify the real storage boundary. For a user journey,
exercise the agreed entry and observations. Controlled dependencies limit
what the result establishes. Isolate cases, control relevant time and data
and clean up through the target's fixture mechanism.

## Check the evidence for this example

For a scenario outline, follow the selected row all the way to its result.
For plain code, follow the test and helpers. Reuse the existing record keyed
by example ID, source revision and actual test identifier.

- A parsed feature can still have undefined, ambiguous or pending steps.
- A bound step can call the wrong action or omit an observation.
- A discovered test can be filtered out, skipped or blocked by setup.
- A passing test can miss the unchanged date. Inspect its observations.

Record the actual subject, command, environment, selected and executed cases,
outcomes and evidence location when a run exists. Preserve earlier failures
and distinguish skipped, blocked, interrupted and unexecuted examples.
Zero discovered cases provide no execution evidence for the example.
An illustrative fixture establishes only its own result.

## Return feedback to the right owner

If the example and result disagree, distinguish an incorrect step or fixture,
an environment failure, a defect in the implementation and a disputed rule.
For instance, a changed date after refusal contradicts the agreed example.
Whether an overdue loan can be renewed is a different product question.
Keep the first failure visible and return the second question for discovery.
A passing implementation cannot settle the policy.

## Sources and limits

Original synthesis informed by
[Cucumber BDD](https://cucumber.io/docs/bdd/) and
[Cucumber scenario state](https://cucumber.io/docs/cucumber/state/).
Evidence and authority distinctions are framework applications of the method.
