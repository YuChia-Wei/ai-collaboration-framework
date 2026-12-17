# RefactorTool for C# workspaces

RefactorTool is an independent command-line application using public Roslyn
`MSBuildWorkspace`, `SymbolFinder` and `Renamer` APIs. It loads a specific project
or solution, produces a reviewable plan, and applies that plan only after
revalidating the workspace and original contents. It requires no IDE. Its NuGet
dependencies belong to the tool, never to the target application.

The supported operations are Rename (#573/#574), Extract Interface (#575)
and Move Namespace for one type (#576). Check the selected release before use.
AICF v0.25.2 does not include Move Namespace.

## Support and coverage

| Input or behavior | Supported scope |
| --- | --- |
| Host | Native Windows x64, Linux x64 (glibc) or macOS arm64 with a stable .NET 10 SDK. Use the same architecture for the apphost, runtime and SDK. |
| Workspace | Explicit SDK-style C# `.csproj`, `.sln`, or `.slnx`; all active project references are loaded as source, including cross-project consumers in the selected solution. |
| Project selection | A project entry loads that project and its dependencies, not unknown reverse consumers. Select the complete solution to include consumers. |
| Target framework | Exactly one evaluated TFM per project; multi-TFM projects are refused even when `framework` is specified. An optional framework must match every loaded project. |
| Configuration | One explicit configuration (`Debug` by default), preserving MSBuild compilation options, nullable context, language version and preprocessor symbols. |
| Conditional code | Only active code in that configuration is analyzed. Files containing inactive code are listed. Other configurations are not claimed covered; review them separately before applying a shared-source rename. |
| Linked source | Explicit links in normal evaluation and files shared by projects are refused. Editable source must be inside its project directory with no symbolic/reparse path components. Read-only inputs are tracked by their supplied paths, resolved file paths and content hashes. |
| Generated source | Source-generator output and physical generated files participate in compilation. Physical source outside the project directory is admitted only under its evaluated `IntermediateOutputPath`. Source-generator output, files under evaluated `IntermediateOutputPath` or `OutDir`, project-relative `obj` and `bin`, `.g.cs` and `.generated.cs` suffixes, and early `auto-generated` markers identify uneditable source. A rename requiring an edit in those files is refused. |
| Other languages | Non-C# projects and incomplete loads are refused. Razor, XAML, reflection strings, binary consumers, serialization and database contracts are not tracked. |
| Restore | Restore the target explicitly first. RefactorTool does not request restore or install packages into the target. MSBuild design-time loading may create/update SDK intermediates under `obj`; preview does not edit authored source. |
| Execution boundary | Use trusted projects. Evaluating MSBuild imports/targets and loading analyzer assemblies executes target-provided build tooling. |
| Rename symbols | Editable source classes/interfaces, ordinary methods, properties, fields, parameters and local variables. Constructor/accessor/event/operator/type-parameter renames are not included. |
| File operations | Rename and Move Namespace produce `modify` entries only. Extract Interface produces one `modify` and one `create`; no deleted/moved documents or project-graph changes. |

Missing metadata, workspace failures, ambiguous selections, collisions and
uneditable related symbols are refusals. A successfully loaded `Solution` alone
is not acceptance. Results report the SDK/Roslyn versions, evaluated projects,
TFMs, configuration, compiler settings, source references and coverage limits.
Normal-evaluation source items and compilation reference edges are compared
with the actual design-time workspace. Unexplained authored additions, omissions
or reference-option differences are refused. Build-only project references
(`ReferenceOutputAssembly=false`) are not compilation edges.

### SDK selection

Run `dotnet --version` from the directory containing the workspace `.csproj`,
`.sln`, or `.slnx` to see the SDK selected for RefactorTool. Use
`dotnet --list-sdks` to see installed versions. The host searches for
`global.json` from the working directory upward. A policy such as
`rollForward: latestMajor` can select SDK 11 even when SDK 10 is installed
and the project's normal build and tests succeed.

For `unsupported_sdk`, run the operation in an isolated project copy with a
local `global.json` specifying an installed, supported 10.x SDK and
`rollForward: disable`. Preserve the original project's configuration.
Verify `dotnet --version` in the copy, restore there and rerun preview. If
preview then reports `incomplete_references`, investigate the workspace
reference diagnostic. The reported transitive-reference case is tracked in
[#616](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/616).

## Select and preview

Create a request using absolute paths. A declaration ID includes its signature,
so overload selection is explicit:

```json
{
  "workspace": "C:/work/Example/Example.slnx",
  "configuration": "Debug",
  "project": "C:/work/Example/Library/Library.csproj",
  "symbol": "M:Example.Service.Get(System.Int32)",
  "newName": "Fetch",
  "renameOverloads": false
}
```

Alternatively replace `project` and `symbol` with `file`, `line` and `column`.
Line and column are 1-based; the column counts UTF-16 code units and must be
inside the identifier. File selection also supports parameters and locals,
which do not have documentation declaration IDs. Whitespace, unresolved or
ambiguous targets are refused; the tool never selects by a bare name search.

```powershell
RefactorTool.exe inspect --request request.json
RefactorTool.exe preview --request request.json --plan rename-plan.json
```

The plan path must be a new `.json` file outside every loaded project directory,
with an existing parent directory and no symbolic/reparse path components.
Use a regular JSON request file. Unix named pipes and device files are refused.
Plans contain source bytes, so choose a private directory. On Unix the tool
requests owner-only access (0600) for a new plan.
The reserved SDK configuration filename `global.json` is rejected. For a
single-project workspace, select a plan directory outside that project's root.
These restrictions keep preview output from becoming a source/configuration
input. Stdout contains a concise JSON summary; the plan
contains evaluated scope, related symbol IDs, every changed file, exact original
and proposed bytes (base64), input hashes, compilation diagnostics and the entire
unified patch. To read the patch in PowerShell:

```powershell
(Get-Content rename-plan.json -Raw | ConvertFrom-Json).patch
```

The patch shows changed lines with nearby context. The exact before/after bytes
are authoritative for encoding, BOM and newline preservation. Unchanged files
are not rewritten. A changed file whose decoded text cannot round-trip to its
exact original bytes, or whose new text cannot use that encoding, is refused.
Keep the plan until the operation has been reviewed and any
recovery need has ended; it contains copies of your source code.

## Move Namespace

Use `move-namespace` to change the namespace of one top-level type within
its project and assembly. Restore the full solution and select it as the
workspace to include callers in other projects. Provide a destination
`namespace` and either the declaration ID shown here or the same file and
position selector used for Rename. Omit `newName` and extraction options.

```json
{
  "operation": "move-namespace",
  "workspace": "C:/work/Example/Example.slnx",
  "project": "C:/work/Example/Library/Library.csproj",
  "symbol": "T:Example.Service",
  "namespace": "Example.Services"
}
```

```powershell
RefactorTool.exe preview --request move.json --plan move-plan.json
# Review the patch, every affected file and the limits before applying.
RefactorTool.exe apply --plan move-plan.json
```

On Linux and macOS use the path to `RefactorTool`. The common
`refactor-plan/1` plan records the original declaration ID in `symbol` and
the new one in `relatedSymbols`. Apply rechecks inputs and recomputes the
operation using the same planner. The changes are confined to existing C#
documents. File paths, project references, assembly names and project files
stay unchanged.

| Case | Behavior |
| --- | --- |
| Declaration | Select one non-generic class, record, struct, interface or enum directly in a named, top-level namespace. Partial, file-local and nested types, delegates and the global namespace are outside the subset. |
| Destination | Use a different nonempty dotted namespace with unescaped C# identifiers. A type collision or compilation error blocks preview. |
| Block or file scope | A sole declaration keeps its namespace style. A shared scope is split into blocks in place so siblings stay in their original namespace and order. Shared scopes with local imports or extern aliases require manual preparation. |
| References | The tool qualifies bound type references, including static imports, type aliases and qualified uses. It retargets namespace imports when the old namespace disappears and retains imports still needed by peers. A peer such as a base interface may need its original namespace made explicit. |
| Refusals | Conditional source in loaded documents, required edits in generated or read-only files, linked sources and the generator restrictions under Extract Interface block the move. A qualifier containing comments that would be lost also blocks it. |

The planner uses public Roslyn syntax and semantic models. It checks the
proposed compilation and compares simple-name bindings, including shorthand
attributes. It also checks implicit method selection in `foreach`, `await`,
deconstruction, positional patterns, collection initializers and LINQ queries.
These checks cover specific language constructs and cannot prove that every
runtime behavior is unchanged. If a checked binding changes,
review the reported site and resolve the conflict before trying again.
Review the diff and run the solution's tests even after a successful preview.
The type's full name changes. External consumers, reflection, serialized
type names, strings, documentation and other build configurations need
separate review. Moving all types in a folder and reorganizing files are
separate operations outside this command.

## Extract Interface

Select the source class using the same file/position or project/declaration-ID
selector. Supply exact declaration IDs for every selected member, an interface
name, namespace (empty string for the global namespace), and a new `.cs` path:

```json
{
  "operation": "extract-interface",
  "workspace": "C:/work/Example/Example.slnx",
  "project": "C:/work/Example/Library/Library.csproj",
  "symbol": "T:Example.Service",
  "members": ["M:Example.Service.Get(System.Int32)", "P:Example.Service.Name"],
  "newName": "IService",
  "namespace": "Example.Contracts",
  "outputFile": "C:/work/Example/Library/IService.cs"
}
```

Use the same `preview` and `apply` commands. Omitting `operation` continues to
select `rename`. Interface options are rejected on Rename requests, and
`renameOverloads` is not applicable to extraction. The tool does not guess a
member list. It creates a public/internal interface matching the class's
accessibility and adds the fully qualified interface to that class's base list.
It preserves every byte outside that insertion, including method bodies and
consumer/DI code. New interface files use UTF-8 without BOM and explicit nullable
annotations/warnings directives matching the selected source context.

The subset uses public Roslyn `SyntaxGenerator`, syntax/semantic models and
compilation APIs, with no dependency on IDE-internal ExtractInterfaceService.
The generated interface must compile, and every generated member must resolve
to the explicitly selected original implementation with matching signature and
constraints. Existing references to introduced interface/namespace names must
retain their semantic binding, so adding a type cannot silently shadow an
imported type in consumer code. The loaded workspace must be free of compilation
errors before extraction.

| Shape | Extract Interface support |
| --- | --- |
| Class | Public/internal, top-level, single declaration, no class inheritance; existing interfaces, primary constructors and generic type parameters/constraints are supported. |
| Methods | Explicitly selected ordinary public instance methods; return/parameter type references, nullable annotations, method generic constraints and ordinary `ref`/`out` parameters are preserved. |
| Properties | Non-indexed public instance properties; only public accessors are emitted. A private setter does not become an interface setter. |
| Refused shapes | Partial/file-local/static classes, records, inherited class implementations, fields, events, indexers, static members, overrides, explicit implementations, init accessors, ref returns, optional/explicitly scoped parameters, unsafe pointer/function-pointer types and attributes on selected signatures or type parameters. |
| Nullable context | Selected declarations must share the class declaration's nullable context. |
| Source generators | Extract Interface refuses source-generator output or generator execution failures reported by the public GeneratorDriver API in either the original or proposed workspace, including previously idle generators activated by the new interface. Analyzer references requiring a newer Roslyn API than the tool are also refused, so skipped incompatible generators are not treated as idle. Its binding check covers authored documents. Rename retains the separate generator support described above. |
| New file | Existing parent directory inside the selected project, outside generated/obj/bin paths; existing files, directories and reparse paths are refused. |
| Compile inclusion | The new path must match exactly one evaluated MSBuild `Compile` glob in its project and none in other loaded projects, using case-insensitive MSBuild item types. Excludes/removes are respected. Explicit-list projects need their own supported glob configuration first; the tool does not edit `.csproj`. Custom build targets, file/item-dependent conditions or property functions, and custom conditional or expression-based Compile rules are refused. Only unconditional literal custom Compile patterns are admitted; raw XML inspection includes inactive imports. Custom imports must use literal, non-wildcard `.props`/`.targets` paths. Custom overrides of SDK import-hook properties (including indirect filename/search properties) are refused; SDK import patterns cannot include the proposed output. This covers the selected configuration with stable evaluation, not arbitrary custom build behavior or other configurations. |

The process loads MSBuild from the SDK directory selected by `dotnet --info`
for the workspace; a version inventory is not treated as SDK selection. Extraction
requires that same selected directory in every loaded project. It queries
compile inclusion there. Those tool dependencies are never added to the target
application. See the public [MSBuild glob API](https://learn.microsoft.com/en-us/dotnet/api/microsoft.build.evaluation.project.getallglobs).

## Rename policy

`renameOverloads: false` selects one method signature. Source interface
implementations, interface declarations and overrides related by Roslyn are
renamed together. `renameOverloads: true` also selects ordinary overloads declared
by the selected method's containing type, together with their Roslyn-related
members. It does not recursively add other overloads declared on implementation,
derived or base types. The summary lists discovered related declarations.
An ambiguous `nameof` overload group is refused for a single-overload rename;
explicitly review the whole-group option to change it. Even with that option,
a group containing methods outside the selected rename scope is refused. Select
the appropriate declaring method to cover its overload group; the tool never
silently expands the rename to unrelated overloads. Relations to metadata-only
declarations are refused instead of breaking the contract.

Resolvable `nameof` and XML `cref` references participate in semantic rename.
Unrelated same-name symbols are preserved. Ordinary strings/comments, filenames,
folders, project names and assembly names are unchanged. New names must be
unescaped C# identifiers. Contextual keywords may be used where the rename
resolves without conflicts. Reserved keywords and member-name collisions are
refused. Public API renames can break external consumers.

Compilation errors are compared before and after the proposed operation with
source-position mapping. Existing errors remain visible and cannot compensate
for new errors elsewhere. New errors or Roslyn conflict annotations prevent a
plan. For method renames, preview also rechecks direct calls to the renamed
methods. A call that binds to a different method, such as a hiding method on
a derived receiver, is refused with `rename_binding_changed` even if the
proposed code compiles. A refusal writes neither a plan nor authored source.
These checks do not establish general behavioral equivalence.

## Apply and recovery

```powershell
RefactorTool.exe apply --plan rename-plan.json
```

Apply checks recorded inputs and recomputes the full semantic plan, so budget
for another preview's worth of SDK and Roslyn work. Changes to source,
project/configuration inputs, referenced metadata, discovered source files or
the plan itself require a fresh preview. Keep a clean backup and pause editors,
formatters and build processes before applying. The tool holds input handles,
opens existing destinations for exclusive read/write access and checks the
original bytes again before writing. Read-only files, hard-linked write targets,
linked source paths and observed input drift fail preflight.

Windows sharing modes deny ordinary writes and deletion of captured files
while those handles remain open. Unix locks are advisory. On Linux and macOS,
apply checks that the path still identifies the open file by device and inode.
It rechecks unedited inputs and verifies the written bytes and paths before
reporting success. An editor can still write between checks or after the last
observation. Directory membership and new files cannot be locked. Do not run
apply concurrently with other writers or treat it as a filesystem transaction.

Existing-file results report `applied`, `original`, `partial` or `unknown`, with their
observed hash when available. An I/O failure after writing begins reports
`partial_failure`; there is no cross-file atomicity claim. Every handle is closed
before the single response is emitted. A failed close marks the affected file
`unknown`, retains its `beforeCloseState` and `beforeCloseHash`, and includes
`closeFailures`. Keep the result and
plan, stop edits, compare every file with the stored before/after bytes, and
restore only the affected files from their `before` bytes after checking for
subsequent user changes. Inspect `partial`/`unknown` files manually. Always create
a new preview before retrying.

For extraction, the tool creates each new output exclusively before modifying
existing files. Plan and source creation use the verified parent directory.
Unix opens each directory component without following symlinks and uses
`openat` relative to the directory handle. Windows keeps directory handles
open against rename or replacement during creation. A competing creator is
never overwritten.
Opening a new file is itself a write: failure can leave a `created_empty` file,
while an output not attempted is `not_created`. A failed create reports `unknown`
because the path may belong to another writer. Successful and partial new-file
writes report `applied` and `partial`. The plan's `create` entry has an empty
`before` field to represent absence, not an empty original file. Recovery must
inspect identity and subsequent edits before removing a created file; never
restore a create entry as an empty file or delete a conflicting writer's file.

Process termination, hardware failure and writers
that bypass OS sharing rules remain outside the observed-result guarantee; the
preserved plan is the recovery source in those cases.

Exit codes: `0` successful inspect/preview/apply; `2` refused or failed before
normal completion; `3` observed partial apply. Stdout is one JSON result except
for `--help` and `--version`. Missing or malformed request and plan JSON files,
including unknown or duplicate fields, return `refused` with code `invalid_input`.

## Build, distribute and install

Choose an executable listed in the selected release manifest. Releases
through v0.25.2 provide only the Windows RefactorTool where available.
The current build supports these native targets.

| Host | Executable | Native CI runner |
| --- | --- | --- |
| Windows x64 | `RefactorTool-<version>-win-x64.exe` | `windows-latest` |
| Linux x64 (glibc) | `RefactorTool-<version>-linux-x64` | `ubuntu-22.04` |
| Apple Silicon | `RefactorTool-<version>-osx-arm64` | `macos-26` |

Download the matching `RefactorTool-<version>-<rid>-notices.zip` and both
`.sha256` files. Compare SHA-256 before running the tool. Use
`Get-FileHash -Algorithm SHA256` on Windows. On Linux and macOS, replace
`<version>` and select the matching RID in this example.

```sh
tool='RefactorTool-<version>-linux-x64'
# Linux
sha256sum -c "$tool.sha256" && sha256sum -c "$tool-notices.zip.sha256"
# macOS, with tool set to RefactorTool-<version>-osx-arm64
shasum -a 256 -c "$tool.sha256" && shasum -a 256 -c "$tool-notices.zip.sha256"
```

After successful verification, run `chmod u+x "$tool"` and `"./$tool" --version`.
Use `"./$tool"` in place of `RefactorTool.exe` in the examples above. Supply
native absolute paths in JSON. On macOS, use physical directories such as
`/private/tmp` in place of symlinked `/tmp` for the workspace and plan.
Use exact path casing. Avoid alternate data streams, reserved Windows names
and nonportable filename characters when choosing a plan or new source file.

The framework-dependent executable uses the installed .NET 10 runtime and
workspace-selected .NET 10 SDK. It extracts Roslyn dependencies and BuildHost
to the .NET bundle cache at launch. Use a private cache. Native CI validates
the macOS apphost signature and runs the executable. Developer ID signing,
notarization, browser quarantine/Gatekeeper behavior, Intel Macs, musl,
emulation and minimum OS versions are outside this acceptance scope.

From this source directory, build on the selected host using PowerShell 7.

```powershell
$work = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid().ToString('N'))
./Publish-RefactorTool.ps1 -Destination "$work/refactor" -Archive "$work/refactor.zip" -Version 0.1.0-dev.1
```

The destination and optional archive must be new. The script selects the
native RID, verifies the single-file layout and stages the dependency licenses
and notices. The optional local ZIP includes the executable and its notices.
Successful pull request acceptance runs retain the native executable,
checksum and notices for 14 days. Downloaded Actions artifacts can require
restoring the Unix execute bit after checksum verification.

Run the downloaded executable from a user-selected location. To update, put
the new versioned executable beside the previous one, verify its checksum, and
switch your command or PATH entry to it. Keep the previous version for rollback.

See `THIRD-PARTY-NOTICES.txt` and `licenses/` in the notices ZIP. Public API
reference: [Roslyn Renamer](https://learn.microsoft.com/en-us/dotnet/api/microsoft.codeanalysis.rename.renamer.renamesymbolasync?view=roslyn-dotnet-5.0.0).
