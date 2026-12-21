# software-development-orchestrator 使用說明

[英文原文](../../src/skills/software-development-orchestrator/SKILL.md) · [繁中譯本](translations/software-development-orchestrator.md)

[回 Skill 目錄](README.md) · [安裝](../installation.md) · [知識選配](../knowledge-packages.md)

來源套件版本為 `0.5.8`。操作名稱以實際安裝的 metadata 為準。

實驗性 `problem-frame-author` 需明確選配安裝；已安裝時，既有專案決策或本次
problem frame／CBF 目的即可直接沿用，無須逐次重問 skill 名稱或選用確認。
它不再是一般預設階段。一般需求、規格與符合性驗證可各自使用。

## 用途與操作

`orchestrate` 將授權開發成果拆成必要階段並協調；`resume` 先將 checkpoint 與當前 project truth 調和後續作業。

例如，使用者不知道在網站哪裡操作或如何找回送出結果時，已選配的 [ui-ux-designer](ui-ux-designer.md) 可先設計旅程或審查現有介面。既有設計足以實作時，可以直接沿用。

例如，重新命名私有方法並更新直接呼叫端，即使涉及數個檔案，也可交給 `local-change-implementer`。若查明該名稱同時出現在公開事件中，先釐清事件相容性、受影響的消費端及驗證範圍。已有決策與授權涵蓋整項變更時，改由 `slice-implementer` 承接；相容性要求仍未定時，先交回負責人確認。其他情境見[專家選擇表](../../src/skills/software-development-orchestrator/references/orchestrate.md#choose-the-next-work-from-the-unresolved-question)。

選好 skill 後，主代理可以在原對話直接套用。例如同一項行為變更涉及實作、呼叫端與測試，可由一人完整處理。若使用者已指定 worker，整個切片由該 worker 承接；若專案同時要求獨立審查，另由審查者對照固定版本與驗收條件。兩條能隔離驗證的升級路徑也適合分工。實際委派時再讀取[模型選擇與交接指引](../../src/skills/software-development-orchestrator/references/delegation.md)。

## 輸入與輸出

提供開發成果、驗收、授權、已採納 artifact、專案規則、可用 capability、指令或既有 checkpoint；輸出有比例的 stages/owners/dependencies、實際結果、驗證、未解 handoff 和 closeout/checkpoint。

## 何時用／界線

複合、多階段工作才用；小型局部變更不需完整管線。它不規定 record schema、storage、provider 或 installation，也不恢復已退役的 0.1 workflow-record tool。

## 範例請求

不確定該直接使用一項技能還是協調多個階段時，請看[從訂單測試設計延伸到實作和驗證](../first-task.md#下一步取決於還缺什麼)。

使用 `software-development-orchestrator orchestrate`，以既有需求、架構決策與驗收條件規劃並推進這個 API 變更；保留每個外部寫入的授權邊界和未解決 owner 決定。

## 知識

無套件綁定。

## 接續已核定的工作

假設交接已附上匯入格式與通過的解析測試，現在只需調整匯出內容。
先核對解析邏輯、輸入與環境是否仍相同。可以沿用的結果註明原始出處，
本次另驗證匯出內容。若共用欄位也有變更，就補驗受影響的解析案例。

交接提到 Issue 編號時，保留原本的提供者與編號。先看下一步是否需要讀取或變更 Issue，
也要考慮專案有沒有要求查核線上狀態。單純沿用交接決定時，可以略過提供者操作指引。

## Issue 操作設定

在專案明確選定的 `config_version: 2` 設定檔，以
`skills.software-development-orchestrator.issue_control` 選擇方式；本來源 repo
使用 `.ai/project/framework.json`。Installer 不自動建立或改寫這項 project 設定。
這項來源能力使用新的 `instruction-settings` metadata 分支，須搭配支援它的 engine；
舊 loader 會拒絕新欄位，不會把它當作 filesystem store 設定。精確規則見
[issue-operation 設定契約](../../src/skills/software-development-orchestrator/references/issue-control.md)。

| 值 | 行為 |
| --- | --- |
| 缺省或 `""` | 不指定 framework route；agent 依當前工具與專案權限操作，仍須核對實際 provider 和命令 |
| `{"mode":"experimental","route":"issue-control"}` | 明確選擇未來實驗性 skill；目前尚未提供，因此所需操作 unavailable，不退回其他工具 |
| `{"mode":"project","route":"team-issue-skill"}` | 使用專案指定的實際 skill 或 MCP entry；可指向團隊自有 Azure DevOps 等工具，名稱須換成真實 route |

每次 `orchestrate` 或 `resume` 都要重新確認專案選擇。未指定設定檔時採用套件預設，
無須自行搜尋。已指定就重新讀取並驗證，即使這一步不用操作 Issue 也一樣。
檔案失效或明確指定的工具不可用時，停止相依操作，不會自動改用另一個工具。

需要查詢或寫入時，先按設定核對實際工具、項目歸屬與操作權限。
變更設定不會授權寫入、安裝工具或遷移舊項目。若與原提供者衝突，先釐清再寫入。

獨立 `local-backlog` 已從來源 catalog 與 presets 移除；既有 project records 保留。
新的 issue-control skill 尚在規劃，預計以 GitHub Issue／Project 及明確選用的本機
backlog 為初始範圍，並保留團隊流程差異；本版不宣稱已具備這些 provider。

## 交接時如何沿用驗證結果

先帶入已確認的需求、決策及其來源，只釐清有衝突或尚未決定的部分。比較上次受測的內容、資料、斷言、相依和相關環境，逐項判斷[哪些結論仍然成立](../../src/skills/software-development-orchestrator/references/orchestrate.md#reuse-evidence-by-claim)。

例如，局部修改轉成交付完整的預約切片時，若只是更換負責人，可以引用原本的驗證結果及適用理由。若同時更換資料庫，原先的交易測試就不足以證明新環境能正確回復資料。此時要重驗交易行為，仍適用的純計算測試結果則可保留。

跨任務的共同檢查可安排在整合點。記下尚未驗證或曾失敗的項目，區分沿用結果與本次執行。專案或使用者明定要重新執行的檢查、獨立審查和必要的 PR、安全與發版要求仍須遵守。

## 開始使用

先確認此 skill 已在專案的 runtime entries 中。向 agent 提供上面的操作、
實際範圍與輸入；範例 prompt 是自然語言請求，不是 shell 指令。
明確指定輸出位置及可寫範圍。使用 prefixed 安裝時，選單中的名稱可能是
`aicf-software-development-orchestrator`；canonical package ID 仍為 `software-development-orchestrator`。

此套件提供指令方法，不提供同名 CLI。Agent 依已安裝的 operation
reference 執行；若本次任務需要編輯或測試，使用專案已有且被授權的工具。

## 權威參考

- [Skill 入口](../../src/skills/software-development-orchestrator/SKILL.md)
- [版本、操作、依賴與 runtime metadata](../../src/skills/software-development-orchestrator/skill-package.yaml)
- [references/orchestrate.md](../../src/skills/software-development-orchestrator/references/orchestrate.md)

上述連結方便在來源庫核對；實際使用時應讀取已安裝套件中的相同資源。

按阻礙成果的未知選 owner：需求意圖交 requirement-author；語言、規則與模型歧義交 domain-model-designer；依賴、軟體結構與技術機制交 software-architect。混合問題可先做有界探索，逐段形成可供下一步使用的結果，不強制完整流水線。spec-author 依接受的需求與設計形成系統規格；test-designer 負責測試層級、資料與預期結果來源。技術限制無法滿足業務一致性時，回饋模型 owner，不自行改寫規則。BDD／DDD metadata 可用不代表每次全讀。

獨立 Story 規劃、撰寫、正規化或整份／指定 AC 需求審查，可在可用時選 user-story-author；PRD／Feature／一般需求仍由 requirement-author 處理，不構成必經管線。

## 公開需求內容的強制界線

公開 Epic／Feature／User Story／Issue 必須能獨立說明需求與驗收；授權與
交接必須使用 workflow 機制，不得存入線上 Issue 系統或留言。功能盤點、
設計討論、相依及已完成／待完成／延後的功能摘要可以保留；產品本身的
權限或審核行為仍可作為需求。依內容用途判斷，不使用關鍵字黑名單。
workflow 不可用時如實回報，不能改存 Issue 或宣稱已轉移紀錄。這是來源
指令契約；不代表現有安裝已升級、模型行為已驗收或已發布套件。
