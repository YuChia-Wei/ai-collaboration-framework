# 軟體開發協調｜software-development-orchestrator 繁中譯本

[英文原文](../../../src/skills/software-development-orchestrator/SKILL.md) · [使用說明](../software-development-orchestrator.md) · [技能目錄](../README.md)

> 本頁翻譯 `software-development-orchestrator@0.5.8` 的完整入口，執行以英文原文為準。文內連結指向原套件資源。

<!-- source-sha256: 3718ccce24a7b3d9fc71ceb93e564d184733785c9bea49b3932be65ebad0fcb0 -->

**技能描述**　從高階意圖或既有檢查點開始，協調軟體開發所需的專業階段、授權、驗證、交接與結案。適用於需要安排階段順序的相連工作。範圍明確的單階段請求交由所選專業技能處理。

用 `orchestrate` 將獲授權的開發成果拆成必要階段，逐一推進到取得實際結果。用 `resume` 在接續前核對既有檢查點與目前專案事實。這兩項指令操作皆須閱讀[協調方法](../../../src/skills/software-development-orchestrator/references/orchestrate.md)，宣告見[套件中繼資料](../../../src/skills/software-development-orchestrator/skill-package.yaml)。

依使用者想要的成果、已接受的產物和未決事項選擇階段。保留明確選定的技能與既有授權。小型局部修改無須經歷從需求到發行的全套流程。

專案負責工程規則、工作流程政策、紀錄、命令與外部操作。此技能無須設定、指令碼或儲存區即可運作。每次操作都要[檢查目前設定](../../../src/skills/software-development-orchestrator/references/orchestrate.md#resolve-issue-operations)。不需讀寫 Issue 時，即使未指定 Issue 處理途徑也能繼續交接。明列不可用的專業支援。

此指令套件協調各階段，不實作已退役的 `0.1.0` 紀錄工具，也不遷移其資料。僅憑套件狀態無法證明已執行、審查或驗收。

選擇工作前先辨別未解問題屬於利害關係人期望的行為、領域語言與不變條件歸屬、軟體機制、精確契約或驗證設計。依回饋交還相應負責人，保留共用來源和接受狀態。單憑 GWT 範例或新增類別不會產生新階段。有限範圍的技術實驗需明確指定範圍、證據訊號和停止條件。觀察結果無法證明已通過正式環境驗收。
