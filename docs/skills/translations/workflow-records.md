# 工作流程紀錄｜workflow-records 繁中譯本

[英文原文](../../../src/skills/workflow-records/SKILL.md) · [使用說明](../workflow-records.md) · [技能目錄](../README.md)

> 本頁翻譯 `workflow-records@0.2.0` 的完整入口，執行以英文原文為準。文內連結指向原套件資源。

<!-- source-sha256: 1e7aaa576df123312c5f421060a16597578c4e38467400afe8d561fe3fee14ab -->

**技能描述**　讀取與維護選定的 Git 或 SQLite 工作流程紀錄及本機來源快照，保留識別資訊、授權與復原證據，無須線上轉接器。

需要將一筆目前的原生或群組紀錄匯出為可讀的 `workflow.yaml`、任務 YAML，以及保留原始位元組的文件與附件時，使用[檔案匯出](../../../src/skills/workflow-records/references/file-export.md)。明確選定專案自有的結構描述或範本時，驗證不會插入預設值。檔案匯出與預檢不能取代完整復原封存檔，也不提供歷史匯入或還原轉接器。

若使用明確初始化的離線 Local 檔案權威來源、同一工作流程選用的 SQLite 載體及專案自有的提供者控制，採用新增的[本機群組契約](../../../src/skills/workflow-records/references/local-group.md)與 [CLI](../../../src/skills/workflow-records/tools/local-group.py)。讀寫共用一個選定載體，並保留固定的交付目標。其 SQLite 結構描述與備份格式有別於原生結構描述 1／2／3。遠端描述項預設停用。透過主機處理的 prepare／observe 絕不啟動程式，也無法證明後端已接受。不得將較早的 source-store/2 讀取選擇機制重新解讀為移轉命令權責。

若明確選定統一的 SQLite 權威來源及 Board 來源複本交付，使用新增的[來源儲存區設定檔](../../../src/skills/workflow-records/references/source-store.md)與 [CLI](../../../src/skills/workflow-records/tools/source-store.py)。建立全新的結構描述 2 必須明確選擇，絕不隱性升級 v1 資料庫。保留封存種類與原始位元組、原始識別資訊、固定目標及完全相同的待處理命令。本機接受和複本完成是兩件事，每次主機送出操作仍須明確指定。

版本化的 `/2` 來源儲存區設定檔會初始化全新的結構描述 3，SQLite 為唯一命令權威來源及預設讀取來源。它新增工作流程範圍內的設定修訂版本、不可變的載體世代及明確選定的讀取證明。這些操作絕不升級既有結構描述 1／2 的儲存區。選擇讀取來源不會變更寫入權責。未來設定新增、移除或替換載體時，保留原先已接受的交付目標。

對明確選定的專案與儲存區使用[操作契約](../../../src/skills/workflow-records/references/operations.md)及隨附的 [CLI](../../../src/skills/workflow-records/tools/workflow-records.py)。Board V2 執行橋接僅由另行選用的 `workflow-board-experimental` 套件提供，一般預設組合不包含它。安裝不會啟用該套件，每次呼叫其 CLI 都須明確選擇 `--activate`。核心絕不探索或載入它。核心的來源儲存區設定、prepare／observe 與精確讀取證明只處理本機資料。所有外部操作都由主機明確送出。此處保留不會主動執行的 SourceReplica 契約，以嚴格驗證既有複本歷程及備份。若缺少複本驗證的先決條件，停止該項所選操作，不捨棄待處理資料，也不切換儲存區。此選配技能提供執行檔及完整的本機模組。選用或安裝它不會選擇儲存區、初始化資料庫、遷移紀錄或採用工作流程治理。

取得呼叫者的專案根目錄、要求的操作、紀錄或儲存區識別資訊及允許的作用。相同限定範圍的工作沿用既有授權。依賴所選提供者的操作前，先讀取 `capabilities`。缺少先決條件或提供者不可用時，停止受影響的操作，不得擅自切換儲存區、安裝相依項或儲存設定。

限定範圍的讀取使用 `find`、`context`、`read`、`resume`、`validate` 和 `operation`。保留回傳的修訂版本與完整工作流程參照。僅依呼叫者選定的作用與目的地執行 `checkpoint`、`init`、`create`、`create-task`、`write-document`、`revise-workflow`、`export`、`preflight`、`restore`、`deactivate` 或 `activate`。遵循執行環境對各操作的並行與復原契約。不得虛構重試成功，也不得從程序中斷推斷成功。

回報實際結果、變更狀態、限制及下一步。本機紀錄寫入、匯出或還原無法證明已完成 Git 提交、推送、提供者更新、工作流程、驗收或部署。除非另行要求遷移，既有 Git 紀錄維持在所選提供者上。
