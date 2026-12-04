---
name: test-designer
description: Design or review tests and formal test specifications from source behavior, target constraints and independent expected-value sources. Select proportionate test levels and expressions without implementing or executing tests.
---

# Test Designer

Use `design` to produce or explicitly revise a bounded test design through
[the design method](references/design.md). Use `review` to assess a fixed test
design through [the review method](references/review.md).

`test-designer` is the selected canonical capability; it supplies no alias
or implicit fallback for the retired ID.

The requested result may be test notes, examples, a decision table, a state or
property-based design, GWT scenarios, requested Gherkin, or a formal test
specification. These are expressions of test-design responsibility, not separate
owners chosen by a filename. Use [the formal-test outline](references/formal-test-template.md)
only when a formal test specification is requested and no target template is supplied.
System Specifications and product-facing Behavior Scenarios belong to
`spec-author`, including standalone histories. Select by the requested goal:
behavior authoring versus engineering verification, not GWT wording or examples
alone. Preserve explicit skill selection and resolve a conflicting request
before switching owners. A formal Test Spec needs a concrete project/handoff
reason; a rejection-only scope has no mandatory happy-path quota.

Use design also to normalize an existing test design or formal test specification
within the requested scope. Preserve accepted meaning, source/design IDs and
explicit Given/When/Then structure; normalization is not a new public operation.

Supply the behavior sources and their status, bounded test target, acceptance or
verification goal, actual target infrastructure constraints, testing conventions,
and any requested format or destination. Default to concise test-design notes
in the conversation. Preserve complete supplied designs rather than rewriting
accepted intent merely to change its format.

This package does not require BDD, GWT, Gherkin, a runner, mocking library, language,
DI framework, managed record store or mandatory skill sequence. Follow adopted
target conventions when they apply. A requested `.feature` or property design
does not select or install an execution tool.

For optional knowledge, follow the metadata allowlist and the selected operation's
installed-resource protocol. Select only needed BDD topics or handoff guidance.
Missing optional knowledge leaves named specialist coverage unavailable; common
work grounded in caller sources can continue with that limitation disclosed.
Knowledge selection does not adopt project rules or approve expected behavior.

For history-dependent claims, compare direct state setup with executing the
preceding operations; use the smallest boundary that actually exercises the
risk. Preserve confirmed rule/scenario/step IDs and expectations, adding only
missing verification choices. Follow the [history guidance](references/design.md#state-fixtures-and-operation-histories).
An optional formal Test Spec can retain valuable design while referring to
product rules; migration must preserve identities, failures and execution limits.

Design and review produce no implementation, parsing or executed-test evidence.
Do not change production code, implement tests, install packages or run tests here.
Existing authority for a later implementation can travel with a complete design;
this package creates neither new authority nor a duplicate approval checkpoint.
A discovery-only request can end with bounded questions and provisional examples.
Do not force a test set or resolve business policy on its owner's behalf.

Requirements, Stories, domain models and system specifications can contain
behavioral examples in GWT or other forms. That format does not transfer their
authoring ownership here. Select this skill when the requested output designs
verification boundaries, data, isolation, independent oracle machinery or coverage.
A counterexample that exposes ambiguous policy or invariant ownership returns
to the source/model owner; do not rewrite the requirement merely to make a test pass.
