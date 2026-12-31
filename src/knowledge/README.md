# Software product development knowledge

Start with the decision you need to make. A single example can serve several
purposes. Follow only the links that help with the current question.

| Question | Category | Package selection |
| --- | --- | --- |
| What should the product do, and who owns the rule? | [Shared development methods, rules and templates](engineering-common/README.md) | `engineering-common`. [Problem Frames](problem-frames/README.md) is a separately selectable method for reasoning about the problem and its environment. |
| What failure could escape a check, and what evidence would reveal it? | [Testing and verification](testing/README.md) | `testing` can be used on its own. |
| How does the chosen technology implement that behavior? | [Technology guidance](technology/README.md) | Choose the applicable platform packages and their declared dependencies. |

For example, a workshop has one seat left. The product owner decides what
the second applicant should see. A domain discussion identifies who can
allocate the seat. A test designer decides how to detect two successful
allocations. A developer then checks the transaction guarantees of the
selected storage technology. Keep the product decision in the project and
reuse its ID across those activities.

## From browsing to installation

This page and the technology directory organize the source tree. Package
roots remain peers so existing source links and installation IDs stay stable.
Each package's `content-package.yaml` lists the resources it ships. The
[selection guide](../../docs/knowledge-packages.md) explains dependencies
and how a skill uses the installed resource index and project bindings.
Following a link here grants no additional access in an installed project.
