# Rust

Use this optional package when the target has chosen Rust. Start with its
actual public behavior, package boundaries, toolchain and supported builds.
These are techniques and counterexamples, with no adopted project rules,
required runtime, framework, database or additional knowledge package.

For selected implementation work, [topic navigation](guidance.md) lists
the resource IDs. Read only the resources needed for the current task.

| Question | Topic |
| --- | --- |
| Which failures, units and effects must survive a boundary? | [Language and contracts](language.md) |
| Who owns the value, task or callback after a return? | [Lifetimes and effects](lifetimes.md) |
| What did the build or test actually cover? | [Cargo checks](cargo.md) |
| Can an assertion catch a plausible, compiling defect? | [Three offline examples](examples/behavior.md) |
| Why can one workspace member fail by itself? | [Minimal feature example](examples/features.md) |

The examples need a compatible local toolchain only if you choose to run
them. Keep build output and experiments in an approved disposable location.
A successful example establishes its own behavior. Validate the actual
product separately.
