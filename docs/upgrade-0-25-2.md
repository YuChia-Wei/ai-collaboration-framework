# 0.25.2 發布說明與升級檢查

[回手冊首頁](README.md) · [安裝與選配](installation.md) · [搭配 ArchPrecept](archprecept.md)

從 0.25.1 升級時，**先保留原有的檔案保護，再決定哪些文件只需在本次升級期間固定內容**。
例如，團隊可以在驗收後繼續編輯協作指引的譯本，同時要求技能讀取規則前核對英文原文。
未選用 .NET 的專案也能使用這項變更。已使用 ArchPrecept 的專案另請檢查下方的建置診斷。

線上手冊隨 `main` 更新。要取得 0.25.2，請按[該版下載與驗證步驟](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/v0.25.2/docs/installation.md#1-先取得並驗證已發布封存檔)操作。
0.25.2 僅提供 Windows x64 的 RefactorTool。跨平台支援與 Move Namespace 請見 [0.25.3 升級指引](upgrade-0-25-3.md)。
從 0.25.0 升級時，另請查看 [0.25.1 的模型政策與搬移收據說明](upgrade-0-25-1.md)。

## 決定哪些檔案需要持續保護

沿用 Catalog 1、Engine 2 和安裝 API 2。舊 lock 沒有 `operation_only` 時，原有釘選仍持續有效。
先用 0.25.2 的引擎和完整舊釘選產生 `plan`，逐項看 `details.input_scope`。
看到 `review_previous_pin` 為 `true` 時，請查明原先保護這份檔案的目的。無法確認就保留原保護。

| 用途與範例 | 計畫中的 `scope` | 完成升級後要改檔案時 |
| --- | --- | --- |
| 已釘選的選擇檔、用戶端設定或需要持續核對的文件 | `persistent` | 透過新的計畫審閱改寫並更新釘選。 |
| 某項規則綁定的採用依據，例如 `AGENTS.md` | `authority` | 重新審閱受影響的規則與綁定，更新選擇檔中的摘要，再產生子集與計畫。 |
| 只在本次操作保護的一般文件，例如未被綁定的 `AGENTS.zh-TW.md` | `operation` | 完成核對或復原後，可直接用 Git 維護。下次升級要重新核對當時的內容與保護範圍。 |

例如，確認只有譯本需要當次保護時，仍把它的實際 SHA-256 放入 `protected_inputs`。
若本次也要改寫譯本，改用已審閱的 `project_edits`。在計畫請求加入
`"operation_only": ["AGENTS.zh-TW.md"]`，重新產生計畫。套用時沿用相同清單與新計畫的雜湊。
清單須依路徑排序、不可重複，且限於這次有釘選並保留的檔案。
規則依據和 `.ai/`、`.agents/`、`.claude/`、`.codex/` 下的檔案不能列入。
詳見[保護到何時](installation.md#保護到何時)。

技能指定單一知識資源時，引擎會核對所有引用該資源的綁定與規則依據。
若英文原文有未審閱的變動，受影響資源會回報檔案、綁定與規則，其他獨立資源仍可讀取。
讀取全部資源時會檢查所有綁定。兩種讀法都會檢查受管內容、持續釘選的設定及一般文件。

## 升級前後逐項核對

1. **保留舊版與自訂內容。** 保存原 ZIP、引擎、pin、選擇檔、lock 和復原資料。
   用 `inspect` 檢查現況。遇到中斷先使用原引擎[復原](recovery.md)。舊工具可能拒絕帶新欄位的請求或 lock。
   另存[自訂技能、角色和索引的路徑與摘要](installation.md#空預覽與自訂檔案基準)。
   即使 `preserved_unknown` 為空，同層的自訂檔案仍可能在預覽範圍外。
2. **沿用選配。** 從既有選擇檔出發，用同一份新 ZIP 的 catalog、engine 和 pin
   [重新產生子集](installation.md#既有-managed-安裝的調整)。若專案文件已提交修改但與舊摘要不同，
   先[核對 Git 紀錄與採用決定](installation.md#已提交的專案檔與舊-pin-不同)，不要手改 lock。
3. **核准新計畫。** 核對每個檔案的保護範圍、改寫與移除。要移除元件時，在選擇檔取消該項並重做子集與計畫。
   若出現非預期的 `remove` 或 `project-input-omitted`，先查清原因。
   停止受影響的工作階段、工具與其他寫入者，再套用已確認的計畫。核對或復原完成前保持輸入不變。
4. **驗收結果。** 用 `inspect` 確認 `managed-bytes-consistent`，讀回 lock 的 `project_inputs` 和
   `operation_only`，比對自訂檔案與入口。保留前後 lock 的原始位元組、計畫回應、套用請求與回應，
   可[唯讀核對升級摘要](installation.md#唯讀核對升級摘要)。同一技能可以有 Codex、Claude 兩個入口及多份參考檔。
   另請在實際用戶端確認技能能載入。

## 有使用 ArchPrecept 的專案

`dotnet@0.3.14` 更新了 ArchPrecept 0.3.0 的診斷對照與範例。需要這些指引時，請一併選取
[`dotnet` 與 `engineering-common`](knowledge-packages.md)。安裝知識包不會變更現有專案的 NuGet 相依。

- **只用 Contracts。** CT-005 範本將五個 Contracts 套件固定為 `[0.3.0]`，預設為 `net8.0`，
  也可選 `--Framework net10.0`。已產生的專案要自行更新參照。範本沒有引入 Analyzer，也可繼續使用無 ArchPrecept 相依的領域範例。
- **另有安裝 Analyzer。** 升級前後請用同一份程式和設定比對診斷。
  即使沒有 XML 或只選 `core`，實作官方 Entity 契約的型別持有時鐘仍可觸發 APDDD1030，導致建置失敗。
  可由應用層取得時間，再將時間值傳入領域操作。自有契約須核對角色映射與啟用的規則。
- **CI 讀取評估報告。** 請支援 `schemaVersion=2`，分別判讀規則適用性與實際檢查證據。
  [訂單範例與升級說明](archprecept.md#既有專案升級與其他-net-規範)示範如何驗證診斷、專案例外及修正結果。

## 元件版本

相較於 0.25.1，以下 1 個知識包與 9 個技能更新了版本。實際安裝項目以專案 lock 為準。

| 元件 | 0.25.1 | 0.25.2 |
| --- | --- | --- |
| `dotnet` | 0.3.13 | 0.3.14 |
| `code-reviewer` | 0.2.30 | 0.2.31 |
| `domain-model-designer` | 0.1.21 | 0.1.22 |
| `local-change-implementer` | 0.2.29 | 0.2.30 |
| `requirement-author` | 0.2.11 | 0.2.12 |
| `slice-implementer` | 0.2.29 | 0.2.30 |
| `software-architect` | 0.1.20 | 0.1.21 |
| `spec-author` | 0.3.13 | 0.3.14 |
| `test-designer` | 0.4.29 | 0.4.30 |
| `user-story-author` | 0.2.7 | 0.2.8 |
