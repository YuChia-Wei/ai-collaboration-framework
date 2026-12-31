# Specification by Example (SbE)

Use concrete cases to discover, specify and check a rule together. Bring
business, delivery and testing perspectives to the same example. Start with
an existing example if it already answers the question. A useful case can
establish one accepted outcome even while a broader policy remains open.

## Find the example that changes the decision

1. Name the outcome, who depends on it and who can decide the rule. Keep the
   original wording and its source. Distinguish a proposal, a current system
   observation and a decision the owner has accepted.
2. Keep missing circumstances unknown in the original case. In a new
   hypothetical case, vary one relevant fact. Look for a boundary or
   counterexample on which the interpretations disagree. Leave unanswered
   outcomes open for the owner.
3. Refine the rule and keep the few examples that explain its scope, reason
   or exceptions. Use prose, a decision table or named steps as appropriate.
   More data rows cannot settle a policy question.

## Worked decision

A fictional product says "lock the account after five failed sign-ins".
Does a successful sign-in clear earlier failures? Assume one initially clear
account and no other changes. These columns are competing proposals.

| Example | Sequence | Five failures in total | Five consecutive failures |
| --- | --- | --- | --- |
| EX-1 | Fail five times | Lock on the fifth | Lock on the fifth |
| EX-2 | Fail four times, succeed, fail once | Lock on the last attempt | Remain unlocked |

EX-1 cannot settle the disagreement. If the owner accepts only “remain
unlocked” for EX-2, record exactly that case. Other counting rules could
produce the same outcome. Ask whether a success clears **all** prior failures.

Suppose the owner confirms that reset rule. Record it in the existing
specification as AC-5, linked to EX-2. The lock duration remains open.
A timer observed in today's product cannot settle that question. A separate
probe can specify a delay between attempts. Adding that delay to EX-2 would
silently change the case the owner confirmed.

## Keep the example useful

Keep one authoritative rule and refer to the same example IDs and revision
from the story, specification and relevant checks. A BDD team can formulate
EX-2 as Given/When/Then. A team using a table can retain the row directly.
Preserve any format the project has adopted. Neither a feature file nor an
extra specification document is required by this method.

When verifying AC-5, reuse EX-2 and let test design add probes that
distinguish a full reset from a partial one. Link those checks to AC-5.
The product example can stay short.

When a rule changes, review the affected examples with its owner, update
linked checks and retain the old decision with its revision. Identify the
last result for the matching example and implementation. Mark a changed,
unverified example as such. A passing check cannot approve a new rule.

## Further reading

- Gojko Adzic, [Specifying with examples](https://gojko.net/2008/11/04/specifying-with-examples/)
  and [Focus on key examples](https://gojko.net/2014/05/05/focus-on-key-examples/).
