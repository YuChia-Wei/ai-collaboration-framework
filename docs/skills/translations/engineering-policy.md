# 工程政策｜engineering-policy 繁中譯本

[英文原文](../../../src/skills/engineering-policy/SKILL.md) · [使用說明](../engineering-policy.md) · [技能目錄](../README.md)

> 本頁翻譯 `engineering-policy@0.1.2` 的完整入口，執行以英文原文為準。文內連結指向原套件資源。

<!-- source-sha256: c8d83cb9b27104126e7a7e4faa4310d0c73532974233add670613e6d133399cf -->

**技能描述**　檢視選配的團隊工程預設值、檢查 Git 訊息與已提交的參照，或為一項操作找出符合資格的提供者。操作唯讀，須明確提供目標輸入。

依[命令列介面契約](../../../src/skills/engineering-policy/references/operations.md)使用 `inspect`、`check` 或 `resolve`。在選定的目標根目錄執行 `python -I -B <package>/tools/policy.py`。執行前透過目標可信任的安裝確認套件完整性。本套件絕不寫入設定、掛鉤或原始碼。

僅供選用的項目尚未啟用。遵循既有團隊規則並保留退出選項。必要檢查不可用時要回報，不得私自替換驗證器。提供者相符、訊息有效或路徑存在，都無法證明已執行或語意正確。依實際任務核實證據。
