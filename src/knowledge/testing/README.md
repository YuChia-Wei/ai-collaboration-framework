# Testing and verification

Use `testing` to turn an agreed behavior into checks and to interpret their
results. When the expected outcome is still disputed, keep it open for
the product owner. An example can expose the disagreement without deciding it.

Start with one claim and the evidence that could disprove it. Use the
project's approved behavior, vocabulary, test runner and storage locations.
These guides can be read on their own. No particular specification syntax,
language, browser, fixture service or automation platform is assumed.

For selected implementation work, [topic navigation](guidance.md) lists
the journey and evidence topics. A skill needs a matching binding for each
handoff or mutation resource it reads. One binding may cover both when
the same conditions apply.

| Question | Read only the relevant resource |
| --- | --- |
| What must survive from a design to the implemented assertions? | [General test-design handoff](references/TEST-DESIGN-HANDOFF-CONTRACT.md) |
| Would a test catch a particular fault? Why did it survive? | [Mutation testing](references/mutation-testing.md) |
| Which real entry, dependencies and observations would prove this journey? | [End-to-end tests](e2e.md) |
| Who prepares, owns, resets and removes the data? | [Test data and environments](test-data.md) |
| Do two implementations honor the same contract through races, pages and restarts? | [Cross-implementation checks](cross-implementation.md) |
| Can these runs support a latency or memory comparison? | [Performance evidence](performance.md) |
| Where do a user story, a design diagram, a fixture, a script and a run belong? | [Worked example and reusable case record](examples/account-lock.md) |

## From an example to evidence

A product owner can describe the same journey in prose, a table or behavior
examples. Keep the agreed outcome there. If the team uses BDD, carry the
agreed example and its ID through automation. A single example can be
verified by a rule test, a service check or a full user journey depending on
the risk. Its wording alone cannot choose the boundary.

Use this package to plan the entry, controlled data, independent observations
and cleanup. Use the selected technology's guidance for its libraries,
runner and tool output. The project owns executable checks and evidence
from each run. Link existing test specifications by ID. No BDD process or
additional knowledge package is required.

Treat these resources as guidance. They do not grant permission to run
against a service, provision identities, change an environment or adopt rules.
