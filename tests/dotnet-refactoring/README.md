# RefactorTool tests

Run the two test projects directly or through
[`AICF.Dotnet.Tools.slnx`](../../src/tools/dotnet/AICF.Dotnet.Tools.slnx).

```powershell
dotnet test tests/dotnet-refactoring/unit/RefactorTool.UnitTests.csproj -c Release
dotnet test tests/dotnet-refactoring/integration/RefactorTool.IntegrationTests.csproj -c Release
```

SDK-backed preview and apply run on Windows x64, Linux x64 (glibc) and
macOS arm64 when a stable .NET 10 SDK is discoverable. Windows link cases
require `pwsh.exe`. Unix fixtures use symbolic links, `ln` for hard links and `mkfifo` for a request without a writer.
The duplicate-SDK case stages a second physical SDK tree on Unix because the
host resolves a symlink back to its original SDK. Allow space for that copy.
The SDK fixture uses local SDK reference packs and an
empty package source. Set `AICF_TEST_WORK` for a disposable fixture root.
Use a short root on Windows: the duplicate-SDK junction scenario has failed
inside SDK imports with a 274-character path and passed from the system TEMP
directory. The default fixture location uses system TEMP.

To exercise an extracted publication artifact, publish with
[`Publish-RefactorTool.ps1`](../../src/tools/dotnet/refactoring/Publish-RefactorTool.ps1)
and extract the ZIP outside the checkout. Set `AICF_REFACTOR_TEST_ARTIFACT` to
the absolute path to the extracted `RefactorTool.exe` on Windows or
`RefactorTool` on Linux and macOS. Preserve Unix execute permission when extracting.

```powershell
$env:AICF_REFACTOR_TEST_ARTIFACT = 'F:/scratch/refactor-extracted/RefactorTool.exe'
dotnet test tests/dotnet-refactoring/artifact/RefactorTool.ArtifactIntegrationTests.csproj -c Release
```

Use `Boundary=Sdk` for the SDK-backed subset of the normal integration project.
The independent artifact project requires the staged native executable.
Each CI runner checks all three TRX reports for exact counts and zero skips.

## Test boundaries

| Behavior | Smallest selected boundary | Additional evidence in selected profiles |
| --- | --- | --- |
| Write and close failure observations | Three unit cases use injected streams | File integration exercises real directory checks, exclusive create, Windows sharing, Unix path replacement and input drift, hard links and controlled create failures |
| Apply preflight and plan destination | Native integration calls the real command entry with authored plan inputs, independent hashes and real handles, junctions or symbolic links | SDK cases prove that preview captures unedited inputs, retargeted AdditionalFiles can be captured by a new preview, and recomputation rejects stale or forged plans |
| Rename and Extract Interface semantics | Real Roslyn workspace and planner with authored source bytes. A compiled analyzer PE drives the real generator checks for compatible generators. | SDK cases prove actual Analyzer and generated document discovery, generated references and declarations, and rejection of a newer SDK Roslyn ABI |
| Move Namespace | Compiled probes check same-file siblings, cross-project consumers, aliases and preserved behavior. Binding checks exercise silent collisions and extension-method changes. | SDK cases reject stale or altered plans before a write. |
| Workspace and Compile rules | Direct workspace validation rejects configuration injection before SDK selection. The real MSBuild XML parser and custom policy handle raw rule text. | SDK cases evaluate actual Compile globs and imported roots, preserve stable imports, and resolve SDK extension hooks and origin |
| Extracted executable | Native artifact integration checks host architecture, inventory and apphost startup | The executable loads BuildHost and previews and applies cross-project Rename, Move Namespace and Extract Interface |

`Boundary=Preflight` selects native apply and destination validation without
an SDK restore or RefactorTool child process. Only the Windows link scenarios
require `pwsh.exe` on PATH. Missing prerequisites produce skips, which the
required CI test counts reject. `Boundary=InProcess` selects the focused planner and MSBuild XML
cases. The XML cases use the MSBuild installation that built the test assembly
to parse project elements from strings. The Compile inclusion policy cases
also evaluate real SDK projects directly when that installation matches the
fixture SDK. They run the apphost preview otherwise. Other SDK cases run the
source apphost so its SDK selection stays isolated.

See [unit](unit/README.md), [integration](integration/README.md), and
[artifact acceptance](artifact/README.md) for each project's scope.

## Previous acceptance scenario mapping

The numbers are the order of the 64 test methods in the previous
`accept_refactoring.py` at commit `f5f4b4311f9eb47356a10b12e4db5422c22f4ed4`.
Theory rows retain independent expected outcomes. At the semantic boundary,
refusal is a typed failure with authored bytes preserved. Command-backed
refusals also assert the JSON status, code, source-write flag, and absent
preview plan where applicable.

| Previous scenario | Native test or theory |
| --- | --- |
| 01 Selected extraction and consumers | `RefactorCommandIntegrationTests.ExtractionAppliesSelectedContractAndConsumerDispatches` |
| 02 Nullable generics, ref/out and private setter | `ExtractInterfaceTests.NullableGenericContractPreservesRefOutAndPrivateSetterBehavior` |
| 03 Invalid members, output, compile exclusion | `ExtractInterfaceTests.ExactDeclaredMethodOrPropertyIsRequired`, `DuplicateMemberIdsAreRefused`, `InvalidInterfaceOrNamespaceIdentifierIsRefused`, `InvalidOutputPathIsRefused`, extraction rows in `CommandInputTests.InvalidRequestDoesNotWritePlan`, and the literal exclusion with a stable import in `CompileInclusionTests.RejectsRulesThatCanExcludeOrImportTheNewFile` |
| 04 Extract output race, changed input, forged plan | `ApplyIntegrationTests.ExtractApplyRefusesOutputRaceOrForgedPlan` and `PreflightTests.ExtractionApplyRefusesSourceDriftBeforeRecomputing` |
| 05 Unsupported members and visibility collision | `ExtractInterfaceTests.UnsupportedMemberShapesAreRefused` and `DuplicateTypeWouldIntroduceCompilationErrors` |
| 06 File-dependent inclusion and invalid Windows paths | `CompilePolicyTests.RejectsFileDependentCustomProjectXml`, `CompileInclusionTests.RejectsRulesThatCanExcludeOrImportTheNewFile` and the output path cases in `ExtractInterfaceTests` |
| 07 Inactive import, item expressions, target rules, lower-case Compile glob | `CompilePolicyTests.RejectsFileDependentCustomProjectXml` and `CompileInclusionTests.OtherProjectLowercaseCompileGlobCanAlsoIncludeTheOutput` |
| 08 Type and namespace rebinding | `ExtractInterfaceTests.ExistingTypeAndNamespaceBindingsCannotChange` |
| 09 Future imports, SDK hooks, stable positive | `CompilePolicyTests.RejectsFileDependentCustomProjectXml`, `CompileInclusionTests.RejectsRulesThatCanExcludeOrImportTheNewFile` and `StableImportAllowsPreviewAndIsCaptured` |
| 10 Primary constructor and setter parameter attribute | `ExtractInterfaceTests.PrimaryConstructorAndMethodBodyArePreserved` and `UnsupportedMemberShapesAreRefused` |
| 11 Duplicate SDK version under two roots | `RefactorCommandIntegrationTests.SdkPathsCanSelectLocalSdkWhenSameVersionExistsInHost` |
| 12 Cross-project rename with related members, cref, nameof, build | `GeneratorIntegrationTests.SdkGeneratorOutputBlocksExtractionButUnrelatedOutputAllowsRename` |
| 13–14 Selected overload group and related-type exclusions | `RenameTests.OverloadGroupRequiresOptInAndUpdatesNameof` and `OptInDoesNotPullInOverloadsFromRelatedTypes` |
| 15–16 Type, interface, property, field, parameter and local | `RenameTests.TypeRenameUpdatesDeclarationAndConsumer`, `RenamesSelectedPropertyOrField`, and `PositionRenamesParameterOrLocal` |
| 17 Invalid name, documentation ID and position | `RenameTests.InvalidNamesSelectionsAndCollisionsProduceNoEdits` and `PositionOutsideIdentifierAndOverloadGroupAreRefused` |
| 18 Invalid requests | `CommandInputTests.InvalidRequestDoesNotWritePlan` |
| 19 Contextual keyword | `RenameTests.PositionRenamesParameterOrLocal` |
| 20–21 Request directory, invalid plan | `CommandInputTests.RequestDirectoryIsNotAJsonFile` and `InvalidPlanIsRefused` |
| 22 Existing name collision | `RenameTests.InvalidNamesSelectionsAndCollisionsProduceNoEdits` |
| 23–25 Unmodified-input drift, new glob member, tampered edit | `ApplyIntegrationTests.RenameApplyRefusesChangesSincePreview` |
| 26–27 Multi-target and linked source | `WorkspaceIntegrationTests.ExplicitFrameworkDoesNotAdmitMultiTargetProject` and `ExplicitLinkedCompileItemIsRejected` |
| 28–30 Missing reference, project, and compile input | `WorkspaceIntegrationTests.MissingProjectIsIdentifiedWhetherInSolutionOrReference` and `MissingCompileInputIsIdentifiedBeforePlan` |
| 31 Related generated suffix source | `WorkspaceIntegrationTests.AuthoredGeneratedSuffixCannotBeEditedThroughRelatedRename` |
| 32 External override | `RenameTests.RefusesOverrideOfFrameworkMember` |
| 33, 36 Existing and offset-mapped diagnostics | `WorkspaceIntegrationTests.PreviewJsonReportsBaselineErrorsSeparatelyFromNewErrors` and `RenameTests.BaselineDiagnosticsRemainVisibleIncludingMappedOffsets` |
| 34, 48 Explicit conditional configuration and imported framework | `WorkspaceIntegrationTests.ConditionalConfigurationAndImportedFrameworkAreReported` |
| 35 Existing diagnostic versus new collision | `RenameTests.BaselineErrorDoesNotHideNewLocalCollision` |
| 37 Unrelated SDK-generated output | `GeneratorIntegrationTests.SdkGeneratorOutputBlocksExtractionButUnrelatedOutputAllowsRename` |
| 38 Activated, failing, and ABI-incompatible generators | `EngineBoundaryTests.ExtractionRefusesCompatibleGeneratorOutputOrFailure` and `GeneratorIntegrationTests.ExtractionRefusesAnalyzerBuiltAgainstNewerSdkRoslyn` |
| 39 Generated reference and declaration | `GeneratorIntegrationTests.GeneratorReferenceAndDeclarationCannotBeEdited` |
| 40–41 External intermediates and bin ancestor | `WorkspaceIntegrationTests.ExternalSdkIntermediatesAreCapturedWithoutBeingEdited` and `BinAncestorOutsideProjectDoesNotMarkAuthoredSourceGenerated` |
| 42, 44 Canonical input retarget and removal | `ApplyIntegrationTests.CanonicalReadOnlyInputDetectsRetargetAndAcceptsFreshPreview` and `PreflightTests.MissingCanonicalAdditionalFileRefusesBeforeWrites` |
| 43 Editable and plan junctions | `PreflightTests.PlanDestinationJunctionIsRefusedBeforeLoadingTheRequest` and `ApplyIntegrationTests.EditableCompileSourceJunctionIsRefused` |
| 45 Exclusive edited or unedited input handle | `PreflightTests.ExclusiveSourceOrProjectHandleRefusesBeforeWrites` |
| 46 Non-C# solution member | `WorkspaceIntegrationTests.VisualBasicSolutionMemberIsRejected` |
| 47 Read-only reference | `ApplyIntegrationTests.ReadOnlyConsumerRefusesBeforeAnySourceChange` |
| 49, 57 Classic solution folder and project entry graph | `WorkspaceIntegrationTests.ClassicSolutionFolderAndProjectEntryKeepCompilationGraph` |
| 50–52 BOM, missing final newline, compact hunks, CR-only patch | `RenameTests.PreservesBomAndNoFinalNewline`, `CompactPatchOmitsDistantUnchangedContext`, and `CrOnlySourceAndPatchAreByteExact` |
| 53 Ambiguous overload position | `RenameTests.PositionOutsideIdentifierAndOverloadGroupAreRefused` |
| 54 Inherited name collision | `RenameTests.InvalidNamesSelectionsAndCollisionsProduceNoEdits` |
| 55 Configuration injection | `EngineBoundaryTests.ConfigurationCannotInjectAnMsbuildProperty` |
| 56 Caller directory with incompatible SDK | `RefactorCommandIntegrationTests.CallerSdkConfigurationDoesNotOverrideWorkspaceSdk` |
| 58–59 Design-time linked or unexpected sources | `WorkspaceIntegrationTests.DesignTimeOnlySourceCannotSilentlyChangeTheEditableGraph` |
| 60–61 Design-time missing edge and build-only reference | `WorkspaceIntegrationTests.DesignTimeAndBuildOnlyReferencesHaveDifferentMeaning` |
| 62 Malformed source encoding | `EngineBoundaryTests.MalformedSourceEncodingIsRefusedWithoutWrites` |
| 63 Alias and generic nameof syntax | `RenameTests.AliasAndGenericNameofPreserveSyntax` |
| 64 Unsafe source, project-local and SDK configuration plan paths | `CommandInputTests.SourceAndSdkConfigurationNamesAreRefusedBeforePreview` and `ApplyIntegrationTests.PreviewPlanCannotEnterLoadedProjectDirectory` |
| I/O runner | `FileApplyTests` covers partial and unknown states, all close attempts and prior observations, unchanged-input drift, parent replacement, exclusive creation and permissions, empty and unattempted outputs, and recovery for a partial new file. |
