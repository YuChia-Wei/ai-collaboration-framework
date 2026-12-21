# 實驗性工作流程看板｜workflow-board-experimental 繁中譯本

[英文原文](../../../src/skills/workflow-board-experimental/SKILL.md) · [使用說明](../workflow-board-experimental.md) · [技能目錄](../README.md)

> 本頁翻譯 `workflow-board-experimental@0.1.0` 的完整入口，執行以英文原文為準。文內連結指向原套件資源。

<!-- source-sha256: 5803c1da48b3b34a669c77ad8147c44bfbaa03cc212497a1796be2cc36639630 -->

**技能描述**　明確選用實驗性的 Board V2 查詢與命令橋接功能，不選擇儲存區或發送網路操作。

此實驗套件需要明確選用的 `workflow-records` 核心。一般預設組合不安裝這兩個套件。安裝本套件不會啟用它、綁定服務、變更讀取來源或授予外部寫入權。實際線上驗收另行安排。本機測試資料無法證明支援登入、存取控制清單（ACL）、分享或真實用戶端的接續操作。

依呼叫者明確選定的操作，使用[查詢契約](../../../src/skills/workflow-board-experimental/references/board-query.md)與 [CLI](../../../src/skills/workflow-board-experimental/tools/board-query.py)，或[命令契約](../../../src/skills/workflow-board-experimental/references/board-command.md)與 [CLI](../../../src/skills/workflow-board-experimental/tools/board-command.py)。每次呼叫 CLI 都須提供 `--activate`，以及明確且不含機密的綁定與請求。未啟用時，CLI 會在載入執行環境或讀取請求前回傳 `experimental_not_activated`。這些橋接功能會準備並驗證提供的資料，絕不發送網路呼叫、取得憑證、改選身分或自動重試。主機必須另行選擇並授權實際傳輸所產生的作用。

主機送出前，保留完整的原始預備命令。結果不明時，核對原始操作。重播時只能使用完全相同的原始命令。保留原生修訂版本、專案範圍及不透明游標。絕不得以本機驗收結果替代 Board 驗收。

升級原先合併安裝的 `workflow-records` 時，檢視一般安裝程式的計畫。若仍需要 Board 橋接，請明確選取本套件。不得從已儲存的綁定推定選擇或自動編輯設定。核心保留舊複本資料。移除此套件不會刪除待處理命令或改變 SQLite 寫入權責。套件選擇、啟用、本機驗證及線上驗收是不同狀態。
