# 限定範圍的規格符合性驗證｜spec-compliance-validator 繁中譯本

[英文原文](../../../src/skills/spec-compliance-validator/SKILL.md) · [使用說明](../spec-compliance-validator.md) · [技能目錄](../README.md)

> 本頁翻譯 `spec-compliance-validator@0.1.2` 的完整入口，執行以英文原文為準。文內連結指向原套件資源。

<!-- source-sha256: fa46d0e3ce024b3aeb74ea5ed1ae4bd21f3bf60ff8cfa23668d9b02ec90e1a67 -->

**技能描述**　規劃完整的準則與證據涵蓋範圍，依選定準則審查規格語意，或在固定範圍內逐一依必要準則評估真實目標證據。分開陳述結構、語意及執行時結論。

需要完整驗證計畫、依準則進行語意評估，或有證據支持且範圍明確的符合性結論時，選擇此技能。改善編寫草稿或設計 GWT 情境仍由所選的編寫或設計負責人處理。這些成果無須只因本技能存在就增加符合性階段。

從[符合性方法](../../../src/skills/spec-compliance-validator/references/compliance.md)選擇 `plan-validation`、`review-semantics` 或 `assess-runtime`。這些指令操作可以獨立或合併使用。閱讀方法無須 Python、設定、強制編寫套件、來源工作流程或實作管線。

依[報告大綱](../../../src/skills/spec-compliance-validator/references/report-template.md)分列四個階段、完整準則、來源與對象綁定、證據、排除項及限制。選定實際負責格式的能力作為輸入。新版 CBF 的機器結構需要其所屬讀取器提供真實公開結果。本套件不提供私有解析器、結構描述、工具、持久化報告格式、儲存區或機器範本。可選套件相依清單為空。選定的讀取器不可用時要回報。

[舊版資料接收](../../../src/skills/spec-compliance-validator/references/legacy-intake.md)保留選定的 CBF／SWF 語意與原始位元組，不假定機器相容。[dotnet@0.1.0](../../../src/skills/spec-compliance-validator/profiles/dotnet.md) 是須明確選用的指令設定檔，不是 SDK 或全域目標規則，也不會因檔名為 .csproj 就自動套用。其他由目標管理的設定檔需要明確的權威依據與證據要求。

觀察到與必要條件矛盾時，判定為 not-compliant。否則，若缺少必要證據、權威依據或非空的範圍，判定為 unavailable。只有完整涵蓋必要項目才能判定 compliant-within-scope，並精確列出對象與排除項。結構通過絕不等同執行時驗收或通用正確性分數。
