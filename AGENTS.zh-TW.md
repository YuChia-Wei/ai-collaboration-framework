# AGENTS.md

[English](AGENTS.md)

本文件是 AI Collaboration Framework 來源庫協作指南的繁體中文翻譯，英文正本為 `AGENTS.md`。
一般開發請讀取[來源開發政策](.dev/standards/SOURCE-DEVELOPMENT-POLICY.md)，
依該政策判斷驗證、審查、PR 檢查及規範維護要求。

## 適用範圍與權限

- 在系統及執行環境允許的範圍內，依序遵循使用者指示與明確授權、適用路徑下最深層的
  `AGENTS.*`、本指南及其他一般文件。
- 開發產品時以 `src/` 的可編輯資源為準。本專案的規範與紀錄放在 `.dev/`。
  維護自身安裝時，須明確指出安裝目標。使用技能不代表獲准修改該技能。
- 以最小且完整的變更達成約定成果，保留無關工作。除非一併授權，實作、提交、推送、
  建立 PR、合併、變更 Issue 或 Project、建立標籤、建立 Release、發布、使用憑證及
  升級目標專案均須分別授權。
- 若授權缺漏或衝突、範圍將擴大、目標事實尚未釐清、固定的查核對象已變動、缺少必要證據，
  或需要負責人決策，須在寫入前停止受影響的操作。已授權範圍內的一般實作、測試及 CI
  失敗可繼續修復。

## 按需載入資訊

1. 先確認請求、Git 與工作樹狀態、本指南及指定的文件或 Issue，再選擇負責目前步驟的政策或技能。
2. 讀取實際入口及適用的參考文件。僅依目前決策、階段、檔案類型、發現、服務提供者或執行邊界
   擴大範圍。不要預載 README、索引、全部規範、參考資料或歷史紀錄。
   搜尋 `src/`、`tests/`、`.dev/workflows/` 和 `.dev/assessments/` 時限於任務所需範圍。
3. 重要結論須以 Git 追蹤的來源、已驗證紀錄、專案檢查或即時服務查詢確認。採信程式碼圖譜
   前先核對索引版本與涵蓋範圍。缺漏或過期時重建索引或明確改用受追蹤檔案查證。
   搜尋無結果不足以證明不存在。

## 任務路由

先核對[安裝選擇](.ai/project/installation.json)，使用前確認實際入口。以原始 ID 查找
Codex 的 `.agents/skills/<id>/SKILL.md` 或 Claude 的 `.claude/skills/<id>/SKILL.md`。
只有核對中繼資料、維護或釐清差異時才讀取完整產品來源。
[產品目錄](docs/skills/README.md)也列出選配套件。不得手動編輯產生的入口與受管的 `.ai/core/` 檔案。

| 需求 | 技能 |
| --- | --- |
| 評估或比較 AI 協作資訊 | `ai-context-auditor` |
| 維護 AI 協作資訊及規則 | `ai-context-governance` |
| 領域探索或建模 | `domain-model-designer` |
| 軟體架構設計 | `software-architect` |
| 需求、規格或合規檢查 | `requirement-author`、`spec-author`、`spec-compliance-validator` |
| 測試設計、程式碼審查或診斷 | `test-designer`、`code-reviewer`、`diagnostic-analyst` |
| 程式實作 | 已安裝 `code-implementer` 時使用該入口。沿用舊版選配時，單一局部操作使用 `local-change-implementer`，跨責任協調的工作使用 `slice-implementer`。 |
| 決策、經驗紀錄或 PR | `adr-author`、`lesson-author`、`pr-author` |
| 協調相互關聯的開發階段 | `software-development-orchestrator` |

- 程式碼審查須讀取已安裝的入口及適用的路由與發現類型參考文件。執行測試時直接查明專案命令。
- 操作 Issue 前，讀取 [.ai/project/framework.json](.ai/project/framework.json) 的
  `skills.software-development-orchestrator.issue_control`。空字串表示依來源庫 GitHub
  政策使用可用且已授權的工具。明確選取的路由必須可用，並保留既有外部參照。
- 委派前遵循[代理執行規範](.dev/contracts/AGENT-EXECUTION-GUARDRAILS-CONTRACT.md)，
  據此查明已登記的角色與各任務的模型設定。每個工作樹只允許一名受追蹤檔案的寫入者，
  獨立審查維持唯讀。

## 工作流程與變更控制

- 實質修改前切換至專用分支。變更權威來源、AI 協作資訊、路由、包裝入口，或處理多階段及跨工作階段
  任務時，套用[工作流程判斷政策](.dev/standards/WORKFLOW-GATE-POLICY.md)。
  範圍明確的小型工作可直接執行。需保存的唯讀報告遵循[評估政策](.dev/standards/ASSESSMENT-ARTIFACT-POLICY.md)。
- 工作流程模式遵循 [Git 流程](.dev/TEAM-GIT-FLOW-RULES.MD)、
  [工作流程產物](.dev/standards/WORKFLOW-ARTIFACT-POLICY.md)與
  [原生儲存政策](.dev/standards/WORKFLOW-STORE-POLICY.md)。跨工作階段移交時依照
  [交接政策](.dev/standards/WORKFLOW-HANDOFF-POLICY.md)。
- Issue、Epic、Feature、Story、PR、留言與審查須遵守[公開內容規則](.dev/standards/PUBLIC-REQUIREMENT-CONTENT-POLICY.md)。
  不得在這些管道存放執行授權與交接內容。
- 提交前依[提交政策](.dev/standards/GIT-COMMIT-POLICY.md)，從檔案驗證完整提交訊息。

## 執行與證據

- 清冊、路徑、雜湊、結構描述、Git 身分、建置、測試及收據優先使用確定性工具。
  適用時優先使用已獲准的 IDE MCP 重構操作。不得對 PowerShell 自動或保留變數賦值，不分大小寫。
- 跨邊界執行 CLI 或使用已保存路由時，讀取 [CLI 路由契約](.dev/contracts/CLI-EXECUTION-ROUTING-CONTRACT.md)。
  不得默默切換模型、服務提供者、執行介面、憑證或權限。未經明確同意不得保存路由。
- 測試前依來源開發政策檢查實際差異。只有解讀先前結果時才讀取
  [證據指引](.dev/contracts/VALIDATION-EVIDENCE-LIFECYCLE-CONTRACT.md)。
  報告實際結果與限制，分開說明來源、安裝、執行環境與服務提供者的事實。
  設定、歷史紀錄與合併日期不足以證明實際呼叫、CI 成功或驗收完成。

## 資源所有權

- 所有下游套件成員及執行所需資源必須源自 `src/`。納入必要資源或宣告知識相依。
  根目錄的 `tools/` 僅供來源專案協調與驗證。
- 產品手冊放在 `docs/`，專案指南放在 `.dev/guides/`。調整協作資訊的位置或語言時，
  查閱適用的[邊界規範](.dev/standards/AI-CONTEXT-BOUNDARY.md)與
  [語言政策](.dev/standards/AI-CONTEXT-LANGUAGE-POLICY.md)。
  保留專案歷史。`AGENTS.zh-TW.md` 的結構與規範須和 `AGENTS.md` 一致。
  `CLAUDE.md` 匯入英文正本。
- 只有明確選定舊版工作時才查閱
  [保留責任](.dev/standards/SOURCE-DEVELOPMENT-POLICY.md#historical-context--not-an-execution-trigger)。
  若無已驗證的相容程序就停止。例外發布收尾請依據 `releases/` 及
  [來源發布政策](.dev/standards/AI-CONTEXT-SOURCE-RELEASE-POLICY.md)。
