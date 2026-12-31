# Technology guidance

Start with the project's chosen implementation and the boundary at issue.
Check the actual project files, supported runtime and build configuration.
In a mixed repository, follow the package for the affected component.

| Target | Where to start | Installation |
| --- | --- | --- |
| .NET | [C#, ASP.NET Core, persistence, messaging, tests and tooling](../dotnet/README.md) | Select `dotnet` with its declared `engineering-common` dependency. |
| Rust | [Language contracts, ownership, lifetimes and Cargo](../rust/README.md) | Select `rust` independently. |

A query returning no record and a query failing are different outcomes.
Agree on the expected behavior once. Consult [testing and verification](../testing/README.md)
to design checks for both outcomes. Use the relevant technology package to
keep each outcome distinguishable in that implementation.

## Maintaining this category

Link each supported technology to its own package root. Keep reusable
decisions in [shared methods](../engineering-common/README.md), general
verification techniques in testing, and concrete APIs, runner commands and
tool limitations with the technology that owns them. A project supplies
its actual versions, scripts and run evidence.

This is a [source navigation page](../README.md). There is no
`technology` installation ID or automatic selection of all platforms.
