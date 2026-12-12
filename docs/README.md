# AI Collaboration Framework 使用手冊

本手冊說明 Framework 的能力，包括領域建模與軟體架構、協作入口初始化與
升版後對齊、專案 skill／sub-agent 管理，以及 `engine/src/tools/` 安裝入口。
請以所選公開 Release、catalog 與安裝 lock 判定可用能力；
文件更新不會改變已下載的 ZIP 或既有安裝。

手冊位於來源庫的 `docs/`，供使用者閱讀，不屬於下游發佈資源。
ZIP 沒有內附這組文件。安裝命令只需要已下載的 archive，
不需要 clone 本來源庫。手冊中的相對 `src/` 連結是來源參考，可能隨分支更新；
RC4 的舊目錄、固定版本連結與實測邊界保留於 [RC4 安裝說明](installation-rc4.md)，
不能和新入口混用。實際 skill 指令以已安裝副本為準。

## 閱讀順序

1. [安裝說明](installation.md)：下載、選取 skills／知識／adapter、預檢、
   安裝、驗證，以及日後調整與復原。
2. [知識套件與缺少知識的影響](knowledge-packages.md)：哪些能力會減少、
   如何分開安裝與採用規則，以及不安裝知識時可做什麼。
3. [各 skill 使用說明](skills/README.md)：來源 catalog 的 skill 選讀表、操作、輸入、
   產出、範例與限制。
4. [工具型 skills 共通設定](tool-skills.md)：四個 record／CBF 工具的設定、
   `explain` request、生命週期與 provider 邊界。
5. [初始化協作起點](skills/ai-context-init.md)：沿用既有背景與規則，補齊入口、
   可採用的協作基線與第一次任務指引。
6. [Sub-agents](sub-agents.md)：六個可選角色、安裝位置、依任務選型與成本邊界。
7. [自建／客製 skill 管理](skill-management.md)：多檔原稿／投影、
   三方比較、明確路由與恢復；使用前核對實際 engine 版本。

遇到中斷時使用[精確復原指南](recovery.md)；舊布局需要清除重裝時，另讀
[破壞性重裝指南](breaking-reinstall.md)。開始操作前，先核對
[平台與檔案系統支援](installation.md#8-平台與常見問題)。

這些是使用者文件。可重用 skill 的權威指令仍是所安裝套件的 `SKILL.md`、
operation reference 與 `skill-package.yaml`。本來源庫的 `.dev/` 政策、
GitHub Issue 流程及執行紀錄，不會因為使用此 framework 就變成使用者專案的規則。

想讓產品、開發與測試一起讀懂跨功能行為，可從
[編寫產品行為說明書](product-behavior-manual.md)開始：按業務流程連回一般系統契約
與具體行為情境，可內嵌或獨立維護；再讀[訂單與舊 Test Spec 示例](product-behavior-examples.md)。

## 先決定要安裝什麼

| 使用情境 | 選擇方式 |
| --- | --- |
| 只要一項能力 | 明確列出該 skill；必要相依項由 selection contract 檢查 |
| 系統規格、產品情境與驗證設計 | `spec-author` 編寫一般契約與具體歷程；`test-designer` 補驗證設計，正式 Test Spec 按需選用 |
| 一般需求、設計、實作、審查 | 選需要的 skills；可不安裝工程或 .NET 知識 |
| 設計或審查桌面與行動瀏覽器的操作流程 | 明選 [ui-ux-designer](skills/ui-ux-designer.md)，規劃使用旅程、互動狀態與驗收方式 |
| 檢查 Git 提交訊息、檔案與工具能力 | 明選 [engineering-policy](skills/engineering-policy.md)，再由團隊決定採用哪些檢查 |
| 要共通工程方法、命名／測試／審查等參考 | 另外選 `engineering-common` |
| 要配套 .NET 後端架構、實作、範例與規範 | 選 `dotnet`，並滿足它對 `engineering-common` 的必要相依 |
| 要用 Problem Frames 方法釐清世界／機器邊界 | 明選獨立知識包 `problem-frames`，不需要 CBF 工具 |
| 要編寫或審查 problem frame，或保存支援格式的 CBF snapshot | 明選實驗性 `problem-frame-author`；一般 presets 不包含它，方法知識另選 |
| 新團隊或既有專案需要協作起點 | 另選 `ai-context-init` 或 `project-initialization` preset，再執行初始化操作；不需要知識包 |
| 需要可重用委派角色 | 明確選 sub-agents；角色不會自動執行或改選較昂貴模型 |
| 只使用 Codex 或 Claude | 只選對應 adapter；兩者也可同時選 |

Preset 是選擇的起點，名稱不保證包含所有你需要的項目。
例如 `complete` 與 `project-initialization` 分開；新增初始化 skill
沒有偷偷更動既有 preset。完整清單與可直接修改的 selection 範例見安裝說明。

## 使用前的共同觀念

- **安裝與操作分開。** 安裝讓 runtime 找得到 skill；不會自動建立根目錄
  `AGENTS.md`、需求文件、ADR 或 workflow，也不表示已執行測試。
- **設定與授權分開。** 選定檔案路徑、寫入根目錄或 provider，不等於授權
  寫入、發 PR、合併或發布。已給出的明確授權應沿用，不必逐步重問。
- **知識與規則採用分開。** 知識檔存在可以提供參考；要宣稱套用規範，還需要
  專案選定的 binding、適用條件與 authority。未安裝的專業覆蓋應明確標示。
- **查自己的安裝。** [來源庫的安裝選擇](../.ai/project/installation.json)僅供參考。
  請依專案需求選配，並用安裝 lock 核對實際版本。
- **保留專案資料。** `.ai/core/` 與 runtime entries 由 installer 管理；
  `.ai/project/` 與專案工作紀錄由專案擁有。更新前先閱讀 plan 中的增刪內容。

## 已知版本邊界

`software-development-orchestrator` 已恢復開發階段協調；舊的 portable
workflow-v2 紀錄操作已退場，workflow 儲存方式由專案決定。
`standards-promotion` 是未發佈的實驗，不在現行可安裝的 skill 目錄中。
舊版 published-format 升級／復原不能套用新的安裝命令便宣稱相容。
實際 runtime discovery、跨電腦復原與穩定版升級，仍須各自取得對應驗收。

職責沿革可參考[來源庫的變遷說明](../.dev/guides/ai-collaboration-guides/SKILL-RESPONSIBILITY-CHANGES.md)；
它提供歷史對照，不取代下載版本的實際 metadata。

產品文件維護方式見[維護產品文件](maintaining-documentation.md)。共通知識中的
資源所有權、技術選擇與 skill／角色分類方法已包含於 v0.19.0；RC4 ZIP 保持
原樣。本來源專案未安裝知識包，不能由來源文件存在推論本專案已採用其規則。
