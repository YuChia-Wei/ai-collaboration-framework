# .NET 專案如何搭配 ArchPrecept

[使用手冊](README.md) · [.NET 知識套件](knowledge-packages.md) · [ArchPrecept 官方手冊](https://yuchia-wei.github.io/ArchPrecept/)

訂單明細的數量必須大於零。如果呼叫端可以直接寫入 `line.Quantity = 0`，即使團隊有檢查數量的規範，也可能繞過驗證。
本章示範如何用 AICF 說明規則、用 ArchPrecept 在建置時找出寫入位置，再用測試確認拒絕修改時會發生什麼事。

以下以 AICF 原始碼中的 `dotnet@0.3.15` 知識包和 ArchPrecept 0.3.0 為例。兩者分開選用和升級。
若要讓技能參考 AICF 的 .NET 規範，依[安裝說明](installation.md)選取 `dotnet` 和 `engineering-common`。
安裝知識包不會修改專案的 NuGet 相依或啟用 Analyzer。

單獨使用 ArchPrecept 時，不必填寫 `provider-selection.template.yaml`。
要解讀建置訊息，請查閱[診斷對照表](../src/knowledge/dotnet/tooling/on-demand-mechanical-validation/diagnostic-mapping.yaml)中的 `optional_provider`。
若另行評估 [Engineering Guardrails](../src/knowledge/dotnet/tooling/on-demand-mechanical-validation/README.md)，
請依 `provider-contract.yaml` 定義的狀態，用這份範本記錄選用決定。

## 先選要使用的能力

| 團隊需求 | 採用方式 |
| --- | --- |
| 保留既有領域模型，只想在建置時檢查規則 | 在受檢專案使用 `ArchPrecept.Analyzers.Core`，依[角色映射說明](https://github.com/YuChia-Wei/ArchPrecept/blob/v0.3.0/docs/getting-started.md)指定自有介面或型別。 |
| 需要共用領域事件、重播或發送介面 | 按需引用 Contracts，只引用 Contracts 不會執行 Analyzer。 |
| 想先看到一個違規如何被找出 | 跟著下方練習，同時使用 Analyzer 和 Domain 契約。 |
| 暫不新增 NuGet 相依 | 沿用自有模型，依 AICF 的聚合規範審查修改入口，再用領域測試驗證行為。 |

## 接手既有專案時先看哪裡

只要解釋這次建置的診斷，可以直接使用專案提供的設定、輸出與對照表。
選用 ArchPrecept 和要求技能套用 AICF 知識包是兩個獨立的決定。

| 目前能確認的狀態 | 下一步 | 可略過的資料 |
| --- | --- | --- |
| 已選用 Analyzer，建置對應目前版本 | 核對套件版本、實際生效的規則與受檢範圍，再看該診斷能判斷什麼 | 與該規則無關的診斷和安裝教學 |
| 明確未選用 | 依專案契約審查程式、測試及其他必要檢查 | ArchPrecept 的設定與診斷對照 |
| 只有套件參考、設定不明或建置已過期 | 先查缺少的設定或核對受影響的版本。無法確認時，保留程式碼能支持的發現，列明未驗證範圍 | 與缺口無關的設定和範例 |

若任務指定或專案要求採用 AICF 知識，以上三種情況都要先依該技能的知識讀取程序，
核對安裝版本、資源、操作、適用範圍、採用依據與權限。舊的選用紀錄不能取代這次核對。

例如，關帳與記帳若代表同一業務事實，應由應用層取一次時間，傳給兩個紀錄。
`APDDD1029` 只檢查已辨識為 Entity 或 Aggregate 的型別。一般領域事件在
`OccurredOn` 自行讀取 `DateTime.UtcNow`，或透過輔助方法間接取時，都可能沒有警告。
審查 [`AGGREGATE-CLOCK-001`](../src/knowledge/dotnet/architecture/ddd-cqrs/aggregate-standards.md#supplied-time-values)
時，要沿呼叫路徑確認狀態變更與代表同一事實的事件都使用應用層傳入的同一個時間點。

讓測試時鐘從指定的時間開始，每讀一次就往前走。執行一次關帳，確認業務時鐘只被讀取一次，
且關帳、記帳時間都等於事先指定的起點。只比對兩欄是否相等，會漏掉兩欄都寫入預設值的錯誤。
下方的類別、數量與套件版本是練習用的示例，正式判斷以專案契約及實際版本為準。

## 練習：找出兩個可以繞過規則的地方

在空白練習目錄使用 .NET 8 或 10 SDK 和能還原上述套件的 NuGet 來源。
下例用 PowerShell 建立類別庫。若使用 .NET 10 SDK，可將 `net8.0` 換成 `net10.0`。

```powershell
dotnet new classlib -n OrderDemo -f net8.0
Set-Location OrderDemo
```

在 `OrderDemo.csproj` 的 `<Project>` 內加入以下內容。
既有專案如果採用中央套件版本管理，請將版本寫在 `Directory.Packages.props`，
並沿用原有的共用設定，避免重複引用。

```xml
<ItemGroup>
  <PackageReference Include="ArchPrecept.Analyzers.Core" Version="[0.3.0]" PrivateAssets="all" />
  <PackageReference Include="ArchPrecept.Contracts.Domain" Version="[0.3.0]" />
</ItemGroup>
```

這個練習不需要 XML。從 0.3.0 起，Analyzer 會對實作或繼承官方契約的型別自動套用對應檢查。
即使只選 `core` 或關閉命名慣例，以下 `IDomainEntity<int>` 仍會受檢。

將以下內容存為 `OrderLine.cs`。這裡故意開放寫入，讓你確認分析器有檢查到目標程式碼。

```csharp
using ArchPrecept.Contracts.Domain;

public sealed class OrderLine(int id) : IDomainEntity<int>
{
    public int Id { get; } = id;
    public int Quantity { get; set; } = 2;
}

public static class Cart
{
    public static void ClearLine(OrderLine line) => line.Quantity = 0;
}
```

```powershell
dotnet restore
dotnet build --no-restore --no-incremental
```

在建置輸出中找下列兩個診斷。兩者預設為警告，因此建置成功也可能看到它們。

| 診斷 | 位置 | 建議修改 |
| --- | --- | --- |
| [APDDD1025](https://github.com/YuChia-Wei/ArchPrecept/blob/v0.3.0/docs/diagnostics/APDDD1025.md) | `Quantity` 的公開 setter | 將 setter 改成 `private set`，集中管理數量。 |
| [APDDD1027](https://github.com/YuChia-Wei/ArchPrecept/blob/v0.3.0/docs/diagnostics/APDDD1027.md) | `Cart` 直接修改既有明細 | 呼叫明細的領域操作。若目的是移除明細，交給訂單處理移除規則。 |

沒看到預期診斷時，先確認編譯該檔案的專案已載入 Analyzer，且型別可被識別為 Entity。
跨專案寫入時，呼叫端也要載入 Analyzer。若提供設定，請檢查 APDDD0001 的設定錯誤，並參考
[APDDD0002 的檢查範圍](https://github.com/YuChia-Wei/ArchPrecept/blob/v0.3.0/docs/diagnostics/APDDD0002.md)。
命令列可能省略資訊等級的診斷。

## 修正後，驗證業務規則

用下面的內容取代 `OrderLine.cs`，再執行相同的建置指令。這次應不再出現上述兩筆診斷。

```csharp
using ArchPrecept.Contracts.Domain;

public sealed class OrderLine(int id) : IDomainEntity<int>
{
    public int Id { get; } = id;
    public int Quantity { get; private set; } = 2;

    public bool TryChangeQuantity(int value)
    {
        if (value <= 0) return false;
        Quantity = value;
        return true;
    }
}

public static class Cart
{
    public static bool ChangeLine(OrderLine line, int value) => line.TryChangeQuantity(value);
}
```

若將 `value <= 0` 改為 `value < 0`，寫入位置仍然符合規則，零卻會被接受。
請在測試專案用初始數量為 2 的明細分別驗證以下情境。

| 輸入 | 預期回傳 | 操作後數量 |
| --- | --- | --- |
| 1 | `true` | 1 |
| 0 | `false` | 2 |
| -1 | `false` | 2 |

若正式模型會記錄事件，先放入一筆待處理事件，再確認拒絕操作後原事件仍在且沒有新增事件。
上面的簡化類別只示範數量變更。

可以將下列任務交給已安裝的 [code-reviewer](skills/code-reviewer.md) 和
[test-designer](skills/test-designer.md)，並附上實際建置輸出、設定檔與變更差異。

```text
請用 code-reviewer 對照 AGGREGATE-MUTATION-001，列出修改 OrderLine 的入口。
說明 ArchPrecept 對每個入口檢查了什麼，標出沒有證據的部分。
再用 test-designer 設計數量為 1、0、-1 的測試，核對回傳值與原有狀態。
若既有模型含待處理事件，說明如何驗證拒絕時事件不變。
```

## 既有專案升級與其他 .NET 規範

從 0.2.0 升級時，先固定程式碼、SDK 和設定，比較升級前後的診斷。五個 Contracts 的公開 API 延續舊版，
只引用 Contracts 的專案仍不會執行 Analyzer。已產生的 CT-005 專案可一起調整五個版本，再執行測試。

**確認哪些規則會自動執行。** 安裝 Analyzer 後，官方 Entity 與 Aggregate Root 會自動套用
APDDD1003 和 APDDD1025～1032。試著在練習最初開放寫入的 `OrderLine` 加入
`private TimeProvider Clock { get; } = TimeProvider.System;`，即使沒有 XML，
建置也會因 APDDD1030 失敗。一般方法接收時鐘則是資訊等級的 APDDD1031。
依 `AGGREGATE-CLOCK-001`，由應用層取得業務時間，再將時間值傳入領域操作。重播時使用事件原本的時間。
官方值物件、Repository 和事件介接程式也有[各自的預設檢查](https://github.com/YuChia-Wei/ArchPrecept/blob/v0.3.0/docs/product/analyzer-policy.md#目前預設與選用)。

**核對專案例外。** 若專案決定暫停 APDDD1030，在受檢專案的 `<ItemGroup>` 加入
`<AdditionalFiles Include="archprecept.project.xml" />`，在同目錄建立以下檔案。
已有設定時，只將 `Rule` 合併到原有根元素。重新建置，確認時鐘錯誤消失，原本的公開寫入仍會報警告。

```xml
<ArchPrecept version="1" profiles="core" namingConventions="false">
  <Rule id="APDDD1030" enabled="false" />
</ArchPrecept>
```

若只使用自有契約，仍要讓 Analyzer 辨識角色，並用 `ddd` 或個別 `Rule` 啟用所需檢查。
同一角色可映射多個不同契約。專案設定會整組取代儲存庫中同角色的映射，請列齊要保留的型別與組件。
重複或無法解析的映射會使設定無效。單獨調高嚴重性無法啟用規則。

**更新 CI 的報告讀取程式。** [評估報告](https://github.com/YuChia-Wei/ArchPrecept/blob/v0.3.0/docs/scope-report.md)
改用 `schemaVersion=2`。`applicable` 表示規則適用，`observed` 表示該次編譯有對應的檢查證據。
仍須逐項查看違規和未評估的成員。未提供 XML 時沒有組件設定摘要，仍可能收到違規診斷。

- [診斷與規範對照](../src/knowledge/dotnet/tooling/on-demand-mechanical-validation/diagnostic-mapping.yaml)列出 APDDD1001 的 Repository 契約、APDDD1015 的 Use Case 入口，以及 APDDD1025～1032 的修改入口、時鐘與 I/O 檢查。各條目的 `semantic_sources` 可回查規範原文，`limit` 說明仍需人工審查的情境。
- [CT-005 範例](../src/knowledge/dotnet/testing/domain-contract-examples.md#optional-archprecept-030-consumer)示範五個 Contracts 套件的還原、建置與測試。實際資料庫交易與訊息投遞仍需驗證自己的介接程式。
- [套件與規則對照](../src/knowledge/dotnet/references/policy-rationale.md#archprecept-030-domain-integration)列出各契約的用途。使用其他版本時，請核對 [ArchPrecept 的版本說明](https://github.com/YuChia-Wei/ArchPrecept/releases)。
