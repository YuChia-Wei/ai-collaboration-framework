# AI Collaboration Framework 使用手冊

AI Collaboration Framework 讓團隊按工作選擇 AI 技能、工程知識與協作角色。
你可以只安裝一項技能，例如審查程式碼，也可以讓多個技能接續完成需求、設計與驗證。
線上手冊隨 `main` 更新。下載前請到 [GitHub Releases](https://github.com/YuChia-Wei/ai-collaboration-framework/releases)
確認所選版本已公開發布。從 0.25.2 升級時，請先看 [0.25.3 的跨平台重構工具與元件版本](upgrade-0-25-3.md)。
從 0.25.1 升級時，請先看 [0.25.2 的檔案保護與 ArchPrecept 變更](upgrade-0-25-2.md)。
從 0.25.0 升級時，另請核對 [0.25.1 的模型政策與搬移收據](upgrade-0-25-1.md)。

## 從你的任務開始

在[技能目錄](skills/README.md)中，每項技能都可直接查閱英文原文、完整繁中入口譯本及使用說明。

| 我想完成的事 | 先看這裡 | 完成時可以確認 |
| --- | --- | --- |
| 第一次試用 | [下載與驗證](installation.md#1-先取得並驗證已發布封存檔) → [組裝候選子集](installation.md#5-僅組裝候選子集) → [空專案教學](installation.md#7-檢查計畫套用與復原) | 看到所選技能的入口，且 `inspect` 回報受管內容一致 |
| 試做一項開發任務 | [用一張訂單設計兩個邊界測試](first-task.md) | 使用 `test-designer`，用可重算的預期值檢查 Agent 的回答 |
| 搬移 C# 型別的命名空間 | [選擇 RefactorTool](installation.md#安裝-refactortool) → [預覽並核對參照](upgrade-0-25-3.md#搬移一個型別) | 確認同檔其他型別留在原命名空間，跨專案呼叫仍正確 |
| 檢查 .NET 領域模型 | [搭配 ArchPrecept](archprecept.md) | 能找出繞過領域操作的寫入，並驗證被拒絕的操作不改變狀態 |
| 升級既有專案 | [更新選擇與保護輸入](installation.md#既有-managed-安裝的調整) → [工程政策升級說明](engineering-policy-upgrade.md) | 保留所需技能、自訂規則與檔案保護，知道哪些項目有變更 |
| 建立團隊協作入口 | [初始化指南](skills/ai-context-init.md) | Agent 知道可以改什麼、怎麼驗證、哪些動作需要授權 |
| 換模型後精簡 AGENTS.md | [評估與改寫範例](context-maintenance.md) | 減少無關的必讀文件，維持原有核准條件 |
| 處理安裝中斷 | [復原指南](recovery.md) | 能辨識原操作、復原方向與停止條件 |
| 為既有任務挑選技能 | [常見選擇](skills/README.md#常見選擇) · [容易混淆的情境與分流範例](skills/skill-selection.md) | 從同一句問法辨別要做的決定，選擇技能並檢查回答 |

## 第一次使用

以 Windows、PowerShell 7 和空專案為例，準備 Python 3.11 以上與 PyYAML 6.x。
下載正式版的 Framework ZIP、同名的 `.sha256` 及 `release-manifest.json`。
只試協作技能時，無須安裝 .NET 或複製來源庫。安裝手冊可照著操作，也可把下面的需求交給 Agent。

```text
請先確認 v0.25.3 已正式發布，再依該版安裝手冊，在我指定的空專案 <絕對路徑> 試用 project-initialization。
使用 Codex 和 Claude 入口。先驗證下載檔、列出預計安裝的內容與實際寫入位置。
這次只產生計畫，在 apply 之前停止。
```

這個組合包含 `ai-context-init`。確認計畫並完成安裝後，再請 Agent 讀取已安裝的技能，
依專案現況提出第一份協作入口。若只需要一種轉接器，請用[自訂選擇檔](installation.md#3-檢視-catalog-與選擇規格)。
已有安裝的專案請使用升級流程，避免用初裝範例取代既有選擇。

## 先決定要安裝什麼

| 使用情境 | 選擇方式 |
| --- | --- |
| 只要一項能力 | 明確列出該 skill；必要相依項由 selection contract 檢查 |
| 系統規格、產品情境與驗證設計 | `spec-author` 編寫一般契約與具體歷程；`test-designer` 補驗證設計，正式 Test Spec 按需選用 |
| 一般需求、設計、實作、審查 | 選需要的技能。局部修改、跨元件行為與實作測試都可用 [code-implementer](skills/code-implementer.md)，不必預選知識包。 |
| 整理 E2E、測試環境、資料和效能證據 | 明選 [testing](testing.md)，可獨立於 BDD 與技術套件使用。 |
| 維護 Rust 程式 | 明選 [rust](rust.md)，可單獨使用或另選測試知識。 |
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

## 專題指南

- **需求與測試**　從[產品行為說明書](product-behavior-manual.md)串起契約與情境，
  再看[訂單範例](product-behavior-examples.md)及[訂閱範例](product-behavior-subscription-example.md)。
- **測試與實作**　用[登入案例](testing.md)整理 E2E、資料與證據，或查閱 [Rust 知識與離線範例](rust.md)。
- **技能與知識**　查閱[技能目錄](skills/README.md)、[知識套件](knowledge-packages.md)、
  [工具型技能設定](tool-skills.md)或[自訂技能管理](skill-management.md)。
- **協作與接續**　選擇[子代理角色](sub-agents.md)、[管理團隊角色](sub-agent-management.md)，
  或從[工作流程紀錄教學](workflow-records-walkthrough.md)了解如何接續中斷的工作。
- **.NET 工具**　查看[範本、程式片段、格式化與重構](installation.md#net-generation)的下載方式與平台需求。
- **安裝疑難**　先查[平台與常見問題](installation.md#8-平台與常見問題)和[路徑長度](path-budgets.md)。
  只有確認需要清除重裝時才使用[破壞性重裝指南](breaking-reinstall.md)。RC4 使用[獨立的舊版指令](installation-rc4.md)。

手冊位於來源庫 `docs/`，未隨 ZIP 配送。連到 `src/` 的文件會隨來源分支變動，
實際操作請以所選版本及已安裝的 `SKILL.md`、操作說明與 `skill-package.yaml` 為準。
來源庫的開發規範與 GitHub 工作流程不會自動套用至使用端。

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
