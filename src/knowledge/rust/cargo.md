# Cargo checks by claim

Start with the target's toolchain selection, workspace root, default members,
manifest, feature definitions, dependency kinds, lock policy, build profiles,
supported targets and actual delivery command. Inspect the configured output
and cache locations. Use only approved resources. A missing target, linker,
system library or registry cache limits the corresponding check.

| Question | Example from a workspace root | What remains to prove |
| --- | --- | --- |
| Which members and targets exist? | `cargo metadata --no-deps --format-version 1` | The command describes packages. It does not prove the final feature graph or execution. |
| Can one member compile independently? | `cargo check -p exporter` | Check the actual deliverable and relevant feature combinations in separate invocations. A type check cannot prove linking. |
| Why is a feature active? | `cargo tree -p exporter -e features` and `cargo tree --workspace -e features -i shared` | Compare selection, normal and development dependencies, target conditions and who enabled the feature. |
| Did the intended library cases run? | `cargo test -p exporter --lib` | Record discovered and executed names, ignored and filtered cases. Integration tests, documentation and binaries may require other selections. |
| Can examples in documentation run? | `cargo test -p exporter --doc` for a library or `rustdoc --edition 2024 --test behavior.md` for the standalone page | Check applicable examples, edition, toolchain, dependencies and actual test count. |
| Does the delivered program work? | The project's real build, launch and acceptance commands | Record the selected artifact and observe the real operation, environment and effects. |

### Feature selection can hide gaps

When Cargo builds several selected members together, compatible uses of a
shared normal dependency can enable a combined set of features. One member
may accidentally supply another member's requirement. Compare a workspace
run to the same package built alone. The resolver also distinguishes some
uses by dependency kind and target. Inspect the graph for the actual command.

For a supported optional path, consider default, no-default and the specific
named combination in separate checks. `--all-features` can hide an omitted
default or combine mutually exclusive choices. `--no-default-features` alone
does not prevent another edge from enabling the same dependency feature.
Choose combinations supported by the project. Explain exclusions.

### Scope and reproducibility

- `--all-targets` selects target kinds such as libraries, binaries, tests
  and examples. It does not run on every operating system or replace an
  explicit documentation-test check. `--target` specifies a compilation
  target. Record where the built program actually ran.
- Use the project's lock policy. `--locked` requires the lock to stay
  unchanged, `--offline` restricts Cargo to local availability and
  `--frozen` combines both. Dependencies, toolchains and build scripts
  still need their own prerequisites. Offline Cargo is no execution sandbox.
- Record `rustc -Vv`, `cargo -V`, working directory, package, lock identity,
  profile, features, target, filters, command, status and evidence. Keep
  formatting, lint, type checking, linking, executed tests and runtime
  acceptance separate. A run in one host cannot establish another host's
  behavior.

See the Cargo Book on [feature resolution](https://doc.rust-lang.org/cargo/reference/resolver.html#features)
and [test selection](https://doc.rust-lang.org/cargo/commands/cargo-test.html).
