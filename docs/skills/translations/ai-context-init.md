# AI 協作情境初始化｜ai-context-init 繁中譯本

[英文原文](../../../src/skills/ai-context-init/SKILL.md) · [使用說明](../ai-context-init.md) · [技能目錄](../README.md)

> 本頁翻譯 `ai-context-init@0.2.8` 的完整入口，執行以英文原文為準。文內連結指向原套件資源。

<!-- source-sha256: 0332a3fbdb62c0eb07a96e6fe2399fd03230194c67f0bd4fe3db4537089f9ae8 -->

**技能描述**　運用既有事實、最低協作基準、入口參照與首次任務指引，建立可用的專案協作起點，或更新情境中的事實。保留專案權責與客製規則。不設計產品策略、執行開發任務或安裝 Framework 套件。

用 `initialize` 補齊協作入口並建立最低可用起點，既有程式庫也適用。沿用等效的產品背景與團隊規則，補入選定且缺少的編寫資源。用 `refresh` 選擇性更新已初始化情境中的儲存庫事實、經驗證的命令與導覽。更新時不重新設計現有協作規則、文件責任或優先順序。

持續維護專案自有情境時，若目標專案有治理途徑，預設採用該途徑（`ai-context-governance` 是候選之一）。唯讀情境評估或比較交由稽核處理（可用時可選 `ai-context-auditor`）。尊重明確且在範圍內的操作選擇。事實更新可獨立使用，兩個候選技能都不是套件的必要條件。

兩項操作都要讀[初始化方法](../../../src/skills/ai-context-init/references/initialize.md)。選擇文件位置或初始化空白儲存庫時，讀[專案結構指引](../../../src/skills/ai-context-init/references/project-structure.md)。缺少根入口時，依專案調整 [AGENTS 起始範本](../../../src/skills/ai-context-init/templates/public-root/AGENTS.md)。從已驗證的專案事實與必要防護開始。只為適用的能力採用方法中的[任務分流](../../../src/skills/ai-context-init/references/initialize.md#add-routes-only-where-applicable)。入口不收錄用不到的程序。

[產品情境範本](../../../src/skills/ai-context-init/templates/project-context.md)、[協作基準](../../../src/skills/ai-context-init/templates/ai-collaboration.md)和[首次任務指南](../../../src/skills/ai-context-init/templates/first-task.md)可支援這個起點，無須其他技能或知識包。提供這些資源不代表初始化負責產品方向、完整政策設計或第一項開發任務。當入口、相關事實與參照、工作界線及下一項範圍明確的任務都容易理解，且未知事項與未驗證命令均已明列，就結束工作。

呼叫者提供目標、預期操作與授權寫入範圍。從獲准使用的來源推知既有配置與事實，只詢問證據無法解決的重要選擇。未要求寫入時回傳提案。初始化請求已授權在範圍內進行一般專案文件編輯，已授權的修改無須二次核准。

不強制要求特定執行環境、設定、紀錄儲存區、Framework 安裝或其他技能。以一般檔案工具編寫目標專案自有文件。`implemented` 描述這些指令，無法證明實際觀察到的代理行為、用戶端探索結果、目標就緒狀態、安裝或發行驗收。
