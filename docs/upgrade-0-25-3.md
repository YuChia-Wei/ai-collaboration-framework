# 0.25.3 發布說明與升級檢查

[回手冊首頁](README.md) · [安裝與選配](installation.md) · [搭配 ArchPrecept](archprecept.md)

**從 0.25.2 升級時，請先分清楚要更新哪一部分。** 協作技能與知識包走原有的安裝流程。
RefactorTool 是另外下載的 C# 重構工具，現在也提供 Linux x64 和 Apple Silicon 版本。
只想調整一個類別的命名空間，可以單獨使用這個工具。

線上手冊隨 `main` 更新。下載前請到 [GitHub Releases](https://github.com/YuChia-Wei/ai-collaboration-framework/releases)
確認所選版本已公開發布。仍使用 0.25.2 時，請依[該版安裝手冊](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/v0.25.2/docs/installation.md)操作。
從更早版本升級時，另請核對 [0.25.2 的檔案保護變更](upgrade-0-25-2.md)。

| 你的用途 | 要做的事 |
| --- | --- |
| 更新已安裝的技能或知識包 | 按[既有專案升級步驟](#更新既有專案)檢查變更。只用協作資源時無須安裝 .NET。 |
| 使用 Rename、Extract Interface 或 Move Namespace | 按[平台選擇與校驗說明](installation.md#安裝-refactortool)取得獨立工具，主機需要相同架構的穩定版 .NET 10 SDK。 |
| 使用 ArchPrecept 0.3.0 | 核對[診斷範圍](#核對-archprecept-診斷)。更新知識包不會改寫應用程式的 NuGet 參照。 |
| 維護自動下載流程 | 支援 `framework-release-assets/7`，按 `standalone_tools` 的實際檔名、大小及 SHA-256 選取檔案。若仍下載 0.25.2，保留對 `/6` 的支援。 |

## 搬移一個型別

例如，`Store.Total` 和 `Store.Order` 在同一個檔案，另一個專案透過別名使用 `Total`。
要把 `Total` 改到 `Pricing.Calculators`，請先還原可信任的完整方案並確認編譯無誤。
載入的專案都須是 SDK 樣式的 C# 專案，每個專案只能有一個評估後的目標框架。
只載入類別庫專案會漏掉參照它的應用程式。[工具支援範圍](../src/tools/dotnet/refactoring/README.md#support-and-coverage)

把下列內容存為 `move.json`，將路徑換成主機上的實際絕對路徑。
例如，Linux 可將兩處 `C:/work/Shop` 換成 `/home/me/Shop`，macOS 可換成 `/Users/me/Shop`。

```json
{
  "operation": "move-namespace",
  "workspace": "C:/work/Shop/Shop.slnx",
  "project": "C:/work/Shop/Library/Library.csproj",
  "symbol": "T:Store.Total",
  "namespace": "Pricing.Calculators"
}
```

下例使用[安裝步驟](installation.md#安裝-refactortool)驗證過的 `$Tool`。先建立僅自己能讀寫的工作目錄，
在該目錄準備請求。計畫檔必須位於所有已載入專案以外的實體目錄，並且尚不存在。

```powershell
& $Tool preview --request move.json --plan move-plan.json
if ($LASTEXITCODE -ne 0) { throw '預覽失敗，請查看工具回傳的原因' }
$Plan = Get-Content -LiteralPath ./move-plan.json -Raw | ConvertFrom-Json
$Plan.patch
$Plan.limits
```

預期 `symbol` 是 `T:Store.Total`，`relatedSymbols` 包含 `T:Pricing.Calculators.Total`。
核對宣告、別名、匯入、完整名稱及呼叫端。`Order` 仍屬於 `Store`。
共用的命名空間可能拆成數個區塊。檔案、目錄、專案參照和組件名稱保持原樣。

**先備份、審閱並暫停其他寫入程序。** 計畫含原始碼，請妥善保管。確認後在同一工作目錄執行下一步。

```powershell
& $Tool apply --plan move-plan.json
if ($LASTEXITCODE -ne 0) { throw '請保留計畫和執行結果，核對每個檔案後再繼續' }
```

- 首版限同一專案與組件內、明確命名空間中的單一頂層非泛型型別。支援區塊式與檔案範圍命名空間。
  遇到 partial、巢狀型別、條件編譯、需改寫已標為產生碼的檔案、共用範圍有區域匯入或名稱衝突等情況會拒絕。
- 來源產生器的檢查涵蓋整個已載入的方案。搬移前後只要有產生器輸出、偵測到產生器執行失敗，
  或 Analyzer 需要較新的 Roslyn API，就算與選定型別沒有直接關聯，預覽也會拒絕。
- 工具會檢查參照與多種隱式呼叫，例如 `foreach` 是否改用其他擴充方法。完整型別名稱改變仍可能影響
  其他方案、反射、序列化與設定字串。請另行檢查這些相依處，重新建置並執行應用程式測試。
- 套用時會重新核對輸入及計畫。若輸入已變動，請重新預覽。Linux 和 macOS 的鎖無法阻止所有程式改檔，
  多個檔案也可能只完成一部分。若收到 `partial_failure`，請按[復原說明](../src/tools/dotnet/refactoring/README.md#apply-and-recovery)
  逐一比對路徑及內容，避免覆蓋別人的修改。

## 更新既有專案

沿用 Catalog 1、Engine 2 和安裝 API 2。已有 0.25.2 安裝的專案可沿用原來的選擇與保護範圍。

1. 保存原 ZIP、引擎、pin、選擇檔、lock 和復原資料。用 `inspect` 檢查現況，若有中斷先用原引擎[復原](recovery.md)。
   另存[自訂技能、角色和索引的路徑與摘要](installation.md#空預覽與自訂檔案基準)。
2. 從同一份已驗證的新 ZIP 取得 catalog、engine 和 pin。保留原有的技能、轉接器、知識與綁定選擇，
   依[選擇檔更新步驟](installation.md#精確更新-saved-selection-的-catalog-pins)更新 `catalog.identity`、
   `catalog.catalog_sha256` 和 `catalog.files_sha256`，再[重新組裝子集](installation.md#既有-managed-安裝的調整)。
   先看 `plan` 的改寫、移除及 `details.input_scope`，核對原釘選。要移除元件時，取消該項選擇再產生子集與計畫。
3. 停止受影響的工作階段與其他寫入程序，再套用已審閱的計畫。用 `inspect` 確認
   `managed-bytes-consistent`，比對前後 lock、客製檔案與用戶端入口。保留原始請求及回應供[唯讀核對](installation.md#唯讀核對升級摘要)。
4. 另行管理的 RefactorTool 可保留舊版和授權文件，核對新版後再切換工具路徑。
   換版後重新預覽。移除時只移除自己保存的工具副本，先保留仍需復原的計畫與備份。

## 核對 ArchPrecept 診斷

單獨使用 ArchPrecept Analyzer 時，無須填寫 Engineering Guardrails 的選用範本。
需要技能參考 .NET 規範時，請選用 [`dotnet` 與 `engineering-common`](knowledge-packages.md)。

新版指引補充 Repository 契約的 `APDDD1001` 與 Use Case 的 `APDDD1015`。
`APDDD1029` 只檢查辨識為 Entity 或 Aggregate 的型別。一般領域事件自行讀取系統時間，
或透過輔助方法取時，可能沒有診斷。請確認代表同一業務事實的狀態與事件沿用應用層傳入的時間。
[訂單範例](archprecept.md)提供具體檢查方式。

## 元件版本

相較於 0.25.2，以下 1 個知識包和 6 個技能更新了版本。實際安裝項目以專案 lock 為準。

| 元件 | 0.25.2 | 0.25.3 |
| --- | --- | --- |
| `dotnet` | 0.3.14 | 0.3.15 |
| `code-reviewer` | 0.2.31 | 0.2.32 |
| `domain-model-designer` | 0.1.22 | 0.1.23 |
| `local-change-implementer` | 0.2.30 | 0.2.31 |
| `slice-implementer` | 0.2.30 | 0.2.31 |
| `software-architect` | 0.1.21 | 0.1.22 |
| `test-designer` | 0.4.30 | 0.4.31 |
