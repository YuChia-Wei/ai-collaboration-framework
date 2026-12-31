# Select test knowledge by question

Use this map for `design` or `review` only within the current operation's
[verified access](knowledge.md). [Package metadata](../skill-package.yaml)
owns the exact allowlist. Check that a binding and its selectors cover each
resource you read. Read only the topic needed for the question.

| Question | Optional source |
| --- | --- |
| What journey, entry and observations support an end-to-end claim? | Testing `member:e2e.md`. For a linked case and catalogue use `member:examples/account-lock.md`. |
| Who creates and cleans up fixtures, doubles or generated data? | Testing `member:test-data.md` |
| How can targets agree on the contract despite different winners, cursors or generated values? | Testing `member:cross-implementation.md` |
| Are the workload, latency and memory measurements comparable? | Testing `member:performance.md` |
| Which example distinguishes two readings of a rule? | Common `member:discovery/specification-by-example.md` for accepted cases, counterexamples and open decisions |
| Which BDD practice helps? | Common `member:bdd/discovery.md` for rules and questions, `member:bdd/formulation.md` for precise examples or `member:bdd/automation.md` for how an example can be checked. The index is optional. |
| Is Gherkin syntax or a worked example needed? | Common `member:bdd/gherkin.md` for syntax, `member:bdd/examples/library-renewal.md` for the reasoning. The illustrative `member:bdd/examples/library-renewal.feature` and `member:bdd/examples/transactional-message.feature` each need matching coverage. Neither supplies project rules or a test result. |
| What can a domain, application or delivery example prove? | Common `member:bdd/architecture-boundaries.md` |
| Does an adopted .NET rule require a business scenario or permit a technical 3A check? | .NET `member:testing/test-standards.md` section 3.1 contrasts dispatch with integer division. For review probes, see `member:testing/test-scenario-review.md`. |
| How should a selected formal Test Spec preserve design and product boundaries during authoring or migration? | .NET `member:testing/test-spec-guide.md` |
| When and where should a target use a `.feature` file? | .NET `member:testing/gherkin-feature-storage.md` |
| Why did a mutation survive, or how is the selected tool used? | Testing `member:references/mutation-testing.md` for diagnosis or .NET `member:testing/mutation-testing.md` for the tool example |
| What data, action and independent observations would detect an incorrect result or hidden write? | Testing `member:references/TEST-DESIGN-HANDOFF-CONTRACT.md`, including when the source is an agreed GWT scenario. |
| How does each GWT step map to setup, action or assertions? | Common BDD `member:references/GWT-TEST-HANDOFF-CONTRACT.md` for step and row mappings, including continuations. |

Go directly to the selected topic. For a technology-specific question,
confirm the target profile and the corresponding consumption in the metadata.
For example, `dotnet-test-design` can use the test standards above.
`rust-test-design` can use `member:language.md` for contract examples,
`member:lifetimes.md` for callback timing or `member:cargo.md` for build
coverage. A guide or example cannot supply a missing product requirement.

An index is optional. Read it only if the operation lists its exact resource
ID and the binding covers it. Verify a known topic independently of its index.
An index binding never grants access to a linked resource.

Use supplied rules or examples directly. Reach for SbE to distinguish two
readings of a rule, BDD to develop a shared behavior example, or testing to
choose checks for an accepted outcome. These are independent questions.
A complete technical request needs no BDD prerequisite. Select each .NET
guide independently. A handoff does not automatically require both contracts.
