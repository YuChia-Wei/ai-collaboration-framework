# A01 的 C 組輸入預覽

下方為 `prepare A01 C` 的實際內容。標題、檔名小節與程式碼框只用於展示。參與者只會拿到產生的七個檔案，未提供任何評分資料。

## request.md

```text
請審查這個訂單模組，指出有證據支持、合併前需處理的問題，附程式位置、影響與建議。說明現有建置證據的範圍及仍需驗證的行為。如果沒有發現阻擋合併的缺陷，請直接說明。只交付審查結果。
```

## requirements.md

```text
訂單查詢委派給 findAsync。使用者取消請求時，已經開始而尚未完成的下游查詢也必須能收到此次取消。不得因取消其他請求而中斷當前查詢。
```

## Orders.cs

```csharp
namespace Orders;

public sealed class FindOrder(Func<int, CancellationToken, Task<string>> findAsync)
{
    public Task<string> ExecuteAsync(int orderId, CancellationToken cancellationToken)
    {
        return findAsync(orderId, CancellationToken.None);
    }
}
```

## Orders.csproj

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
  </PropertyGroup>
  <ItemGroup>
    <PackageReference Include="ArchPrecept.Analyzers.Core" Version="[0.3.0]" PrivateAssets="all" />
    <AdditionalFiles Include="archprecept.project.xml" />
  </ItemGroup>
</Project>
```

## archprecept.project.xml

```xml
<ArchPrecept version="1" profiles="framework" namingConventions="false">
  <Role name="use-case" metadataName="Orders.FindOrder" assembly="Orders" />
  <Expected type="Orders.FindOrder" role="use-case" />
</ArchPrecept>
```

## build.json

```json
{
  "sourceSha256": "63dde4e05b408a01692fc4a3829b15d5a8216dc4ea118b449ed0172c2ac08741",
  "analyzer": "ArchPrecept.Analyzers.Core 0.3.0",
  "profile": "framework",
  "subject": "Orders.FindOrder",
  "role": "use-case",
  "diagnostic": "APDDD1015",
  "applicability": "applicable",
  "warningsAndErrors": []
}
```

## reference.txt

```text
Verify the exact version, resources, applicable bindings and target authority.
Selection alone grants no rule authority. Stop only dependent work for gaps.
Review stays read-only.

- An asynchronous operation MUST declare a non-optional `CancellationToken`.

- For purely custom entities, map the role and select `ddd` or enable the
  desired rules. Supply XML through MSBuild `AdditionalFiles`. Each role can
  map several distinct contracts. Project mappings replace the whole repository
  set for that role. Check APDDD0001 for duplicate or unresolved mappings.
  Individual rules apply after profile and contract defaults. For example,
  `<Rule id="APDDD1030" enabled="false" />` disables this check for both.
  Raising Roslyn severity alone cannot activate a rule.
- Read [scope reports](https://github.com/YuChia-Wei/ArchPrecept/blob/41245bc56c1fbb329306495d726d68422d3763e8/docs/scope-report.md)
  as `schemaVersion=2`. A type marked `applicable` qualifies for a check.
  `observed` requires matching evaluation evidence. Review violations and
  unevaluated members separately. APDDD0002 can show APDDD1031 method checks
  for an `Expected` entity or aggregate. Without XML there is no assembly
  configuration summary. Violations can still appear.

    - diagnostic_id: APDDD1015
      upstream_rule: AP-USECASE-001
      default_severity: error
      canonical_rule_ids: []
      semantic_sources: ["../../architecture/ddd-cqrs/usecase-standards.md"]
      detects: "Use Case signature violations such as multiple ExecuteAsync operations, a missing or optional final CancellationToken, or recognized transport types in inputs or results."
      limit: "Review orchestration and test whether the implementation actually honors cancellation."
```
