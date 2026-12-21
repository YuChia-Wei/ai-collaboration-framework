# 合併請求（Pull Request）｜pr-author 繁中譯本

[英文原文](../../../src/skills/pr-author/SKILL.md) · [使用說明](../pr-author.md) · [技能目錄](../README.md)

> 本頁翻譯 `pr-author@0.1.2` 的完整入口，執行以英文原文為準。文內連結指向原套件資源。

<!-- source-sha256: b98a616d672ae034ebebd1d7733d6e8dcbd77a16983230f34e97f6fb94d31fb8 -->

**技能描述**　依實際 Git 比較準備 PR 內容與紀錄，或執行明確授權的 GitHub PR 讀取、建立及更新。缺陷審查與合併管理各循原有途徑。

使用此獨立技能處理選定的真實 Git 比較、可審查的 PR 內容，或讀取、建立、更新一個 GitHub PR。缺陷審查由選定的審查能力負責。合併、關閉、推送分支和變更 Issue／Project 超出本套件操作範圍，仍由實際提供者或專案負責人依既有授權處理。無須工作流程、ADR、Lesson、來源儲存庫政策或安裝其他技能。專案仍管理自己的紀錄、設定與範本。中繼資料標為已實作只因來源存在，無法證明執行時已驗收、可用或已授權。

1. 閱讀[設定說明](../../../src/skills/pr-author/references/configuration.md)，明確選擇專案與套件根目錄及選用設定檔。Explain 保持唯讀，絕不搜尋備用儲存區。
2. 閱讀[操作說明](../../../src/skills/pr-author/references/operations.md)，選擇獲授權的最小操作。更新前先檢視，使用實際回傳的原始位元組摘要值。
3. 依下方公開內容界線審閱所選紀錄或內容，核對實際結果。寫入失敗或結果不明無法證明已復原，絕不盲目重試。
4. 保留不支援的版本、擴充及無關檔案。安裝、紀錄遷移、外部授權、完成與發布分別決定。

入口為 `python <absolute-package>/scripts/pr.py --request <absolute-request.json|->`。參閱[結構描述](../../../src/skills/pr-author/schemas/pr-record.schema.json)、[預設範本](../../../src/skills/pr-author/templates/pr.md)及[合成範例](../../../src/skills/pr-author/references/example.md)。

GitHub 操作使用套件另行宣告並管理的[轉接器契約](../../../src/skills/pr-author/references/github.md)與[入口](../../../src/skills/pr-author/scripts/github.py)。在本機準備不授予發布權，模式與授權欄位無法證明具備權限或獨占存取權。

## 公開內容界線

公開 PR 說明、留言與審查討論沿用公開 Issue 的界線。描述問題、變更後的行為、範圍、驗證與缺陷審查證據、限制及相關需求，讓讀者無須依賴私人對話。產品權限行為可能是相關技術內容。

不得發布代理執行授權、核准或修訂歷程、交接、接續指令或執行檢查點。這些資訊應保留在目標專案的工作流程機制中，不得以公開 PR 或留言充當備用儲存區。若機制不可用，向呼叫者回報缺少的能力，不發布執行紀錄，也不宣稱已移交。

準備、修訂或發布前，核對實際撰寫及呈現的內容，包括目標選定的範本與參照。在範圍內替換衝突的範本要求，絕不只因範本要求就填寫授權或交接章節。保留技術證據與原有產品意涵。按目的分類，不依禁用詞判斷。結構驗證通過與提供者操作成功都無法證明這項語意檢查通過。
