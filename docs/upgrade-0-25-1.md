# 0.25.1 發布說明與升級檢查

[回手冊首頁](README.md) · [安裝與選配](installation.md) · [模型政策](sub-agent-management.md#升級既有模型政策)

從 0.25.0 升級時，先保留目前選擇和專案規則。**更新受管檔案後，再決定是否調整模型政策與協作入口。**
即使安裝結果為 `unchanged`，模型選擇仍可能需要檢視。

本頁說明 [0.25.1 正式版](https://github.com/YuChia-Wei/ai-collaboration-framework/releases/tag/v0.25.1)。
線上手冊跟隨 `main` 更新。0.25.1 的引擎不支援 [0.25.2 的 `operation_only`](upgrade-0-25-2.md#決定哪些檔案需要持續保護)。
若手上是 [0.25.0](https://github.com/YuChia-Wei/ai-collaboration-framework/releases/tag/v0.25.0)，
可查[該版手冊](https://github.com/YuChia-Wei/ai-collaboration-framework/tree/v0.25.0/docs)。
0.25.0 的引擎沒有下述 `details.sub_agent_policy` 或 `migration-plan`，目錄收據衝突也可能只給通用訊息。

## 哪些變更會生效

| 使用情境 | 升級後取得 | 仍由專案決定 |
| --- | --- | --- |
| 實作、測試與審查 | 已選技能按任務指向需要的細節。有效的交接決定與驗證結果可沿用，輸入、程式或環境改變時重驗受影響部分。 | 哪些證據仍有效、是否操作 Issue、是否採用選配知識與 [ArchPrecept](archprecept.md) 的哪些規則。 |
| .NET 與工程知識 | 已選知識把通用規則、團隊預設與範例分開。測試目的決定情境寫法，範例值須按目標型別、契約及隔離需求替換。 | 核對專案實際規則與工具。採用 GWT 的情境要求和採用 BDDfy 的工具選擇可以分開審查。 |
| 建立專案入口 | 選用 `ai-context-init` 後，建立入口時按實際能力安排指引。 | 既有 `AGENTS.md`、`CLAUDE.md`、索引和團隊規則須另行檢視。安裝技能不會重寫它們。 |
| 管理子代理 | 新引擎顯示政策狀態，並可另行產生遷移提案。 | 保留或採用哪些任務、模型與推理強度，以及是否修改原生用戶端設定。 |
| 專案曾搬移目錄 | 新引擎會指出收據、根目錄、lock 或搬移後狀態的衝突並建議下一步。 | 由負責人確認原始紀錄與後續變動。工具不會自動清除收據。 |

在採用這套 .NET 測試規範的專案中，假設倉庫規定每箱最多六件，必須全數出貨並使用最少箱數。**已知**訂單有七件，
**當**倉庫安排出貨，**則**應準備兩箱。一箱會漏貨，三箱會浪費包材。
即使計算只有一行，這仍是能讓出貨人員確認的 SbE／BDD 業務情境，撰寫測試時保留具名的
Given／When／Then 步驟。若只驗證通用整數除法的向上取整，且沒有情境或步驟要求，
才可用 Arrange／Act／Assert（3A）。兩種測試都需要獨立的預期值。
詳見[測試設計](skills/test-designer.md)與[知識套件](knowledge-packages.md)。

## 升級前與套用時

1. **記下基準。** 保留舊版 ZIP、engine pin、選擇檔、`.ai/framework.lock`、復原資料及專案自訂內容。
   先用 `inspect` 檢查現況。受管檔案有漂移或存在中斷操作時，先依[復原指引](recovery.md)處理。
   套用前依[自訂檔案基準](installation.md#空預覽與自訂檔案基準)另列同層自訂技能、角色和索引，保存原始位元組與摘要。
2. **從現有選擇出發。** 核對技能、知識、轉接器、命名和 bindings，以同一份目標 ZIP 的 catalog、
   engine 與 pin 重新產生子集。只安裝部分技能的專案可以維持原選擇。
   用新 preset 取代原選擇可能移除仍需要的技能。
3. **看完變更清單。** 沿用現有 lock 的實際 SHA-256，逐項核對舊 `project_inputs`、
   受保護檔案與明確編輯。要移除元件時，從選擇檔取消該項、重新產生子集並審查 `remove`。
   比對 `preserved_unknown` 與自行保存的自訂檔案基準。帶 candidate 的 `inspect.details.unknown`
   與 `plan.plan.preserved_unknown` 只觀察舊／新受管成員所宣告的有限套件範圍；空陣列不代表專案沒有自訂檔案，
   也不能證明同層的自訂技能或原生角色已檢查。套用時的 `preserved-unmanaged-path` 是清理空目錄時的
   保留觀察，可能比預覽多，亦非完整盤點。遇到衝突或非預期移除就停下。
   若專案自有 `AGENTS.md` 已提交修改但舊 pin 仍是安裝時摘要，先照
   [已提交檔案的核對範例](installation.md#已提交的專案檔與舊-pin-不同)確認來源與採用決定，再重做計畫。
   詳見[安裝寫入邊界](installation.md#安裝寫入邊界)與[既有安裝的調整](installation.md#既有-managed-安裝的調整)。
4. **確認寫入範圍。** 停止受影響的工作階段、工具與外部寫入者，僅套用已確認的計畫。
   若出現 `layout-migration-pending` 或 `layout-receipt-conflict`，保留原件並依
   [搬移收據診斷](recovery.md#規劃時遇到舊目錄搬移收據)分流。專案更名後，即使兩份收據雜湊相符，原計畫也可能綁定不同根目錄。

## 升級後檢查清單

1. **確認安裝。** 再跑 `inspect`，確認 `managed-bytes-consistent`。比對 lock 中的來源與選擇、
   實際安裝的技能版本及 Codex／Claude 入口。另查用戶端是否發現並載入預期入口。
2. **比對自訂內容。** 核對 `.ai/project/`、專案自訂技能、角色、規範與用戶端設定。
   逐項比對套用前保存的路徑、原始位元組與摘要，確認預期檔案都存在；即使預覽為空也要核對。
   對照 `preserved-unmanaged-path`，調查未在基準中的項目；保留手寫例外及授權條件。
3. **檢視模型政策。** 按下節處理 `details.sub_agent_policy`。若選擇採用遷移，另行審核並套用政策計畫。
4. **刷新專案入口。** 以實際選擇更新 `AGENTS.md` 的命令、導覽與角色。若 `CLAUDE.md` 引用它，
   確認引入路徑和 Claude 專有補充仍有效。可以用已選的 `ai-context-init refresh` 刷新事實，
   需要改規則時再依[協作入口維護](context-maintenance.md)處理。
   若入口列入最終 `project_inputs`，修改前先依[既有安裝調整](installation.md#既有-managed-安裝的調整)
   規劃精確 project edit 並重新核對 lock；若亦為 binding authority，須重新審閱該規範及綁定。
   不要在完成 pin 核對後直接改字，導致後續資源讀取進入 drift。
5. **試一個真實任務。** 例如請 Agent 只讀審查一個業務測試，指出情境、預期值來源與適用規則。
   確認所選技能和分析工具確實被使用，並記下尚未驗證的能力。沒有啟用子代理的專案可略過派送檢查。

可以先請 Agent 做一次唯讀檢查。

```text
請用我指定的升級套件與專案目前的 lock，核對實際選用的技能、知識及轉接器。
比對 AGENTS.md、CLAUDE.md 和手寫規範，分開列出過期的事實與需要團隊決定的規則。
若模型政策不同，列出可確認的歷史依據、會改變的任務和保留的客製選項。
這次只回報差異與證據，不寫入專案、不套用政策、不呼叫模型測試。
```

## 模型政策要另外採用

在有 lock 且受管內容無漂移的 `inspect`、既有安裝的成功 `plan` 及成功的 `apply`
（含 `unchanged`）查看 `details.sub_agent_policy.status`。沒有這個欄位時先核對引擎版本與操作結果。
提示不會修改安裝計畫的雜湊，也不會直接改寫政策。

| 狀態 | 下一步 |
| --- | --- |
| `missing` | 專案尚未初始化。需要子代理時才檢視 `defaults`，選定內容後另做 `plan` 和 `apply`。 |
| `unavailable` | 保留原檔。用 `manage-sub-agents.py` 的 `inspect` 檢查路徑、可讀性及格式。 |
| `different` | 查看 `matching_preset` 與 `missing_tasks`。有意保留客製選型時可以維持此狀態。 |
| `aligned` | 政策與引擎預設一致。仍須分別確認可用模型、使用權限和實際派送。 |

使用相同引擎的 [`manage-sub-agents.py` 管理介面](sub-agent-management.md#管理介面)
執行唯讀 `migration-plan`。第 1 版預設 `initial-v1` 的提案會新增一般推理與視覺任務。
0.25.0 的 `visual-v2` 和新預設都是第 2 版，但 Codex premium 的建議由
`gpt-6-astra` low 改為 `gpt-6.3-astra` medium。政策版本相同仍值得檢視實際選型。

客製政策若回報 `baseline-unavailable`，先從版本紀錄確認舊預設，才能提供 `baseline_id`。
無法確認就保留現況並人工比較。核對 `propose`、`keep-project` 與完整的 `plan.proposed`，
尤其是共用同一層級的任務。衝突或安裝輸入保護未解決時不要覆寫。
要採用時，用已審閱的原計畫及其 `plan_sha256` 另行執行政策 `apply`，
再檢查專案政策、原生設定與派送結果。詳見[模型政策升級](sub-agent-management.md#升級既有模型政策)。

## 元件與相容範圍

沿用 Catalog 1、Engine 2 與安裝 API 2。相較於 0.25.0，以下元件更新了版本。
轉接器、技能或知識是否安裝，以專案 lock 和實際入口為準。

| 元件 | 0.25.0 | 0.25.1 |
| --- | --- | --- |
| `dotnet` | 0.3.11 | 0.3.13 |
| `engineering-common` | 0.4.5 | 0.4.6 |
| `ai-context-init` | 0.2.7 | 0.2.8 |
| `code-reviewer` | 0.2.26 | 0.2.30 |
| `domain-model-designer` | 0.1.19 | 0.1.21 |
| `local-change-implementer` | 0.2.25 | 0.2.29 |
| `requirement-author` | 0.2.10 | 0.2.11 |
| `slice-implementer` | 0.2.25 | 0.2.29 |
| `software-architect` | 0.1.18 | 0.1.20 |
| `software-development-orchestrator` | 0.5.6 | 0.5.8 |
| `spec-author` | 0.3.12 | 0.3.13 |
| `test-designer` | 0.4.26 | 0.4.29 |
| `user-story-author` | 0.2.6 | 0.2.7 |

本文涵蓋受管安裝與既有選擇的升級。跨機復原、破壞性重裝與模型實際執行需要各自驗證。
.NET 的案例用於說明規則與測試選擇，本版沒有新增可執行的完整參考應用程式。
