# 需求編寫｜requirement-author 繁中譯本

[英文原文](../../../src/skills/requirement-author/SKILL.md) · [使用說明](../requirement-author.md) · [技能目錄](../README.md)

> 本頁翻譯 `requirement-author@0.2.12` 的完整入口，執行以英文原文為準。文內連結指向原套件資源。

<!-- source-sha256: f8fd2acaa59012f12306e1f94849c420c482316892c14550b246c497552126ef -->

**技能描述**　探索範圍明確的需求，或依利害關係人意圖、業務規則、來源材料與可觀察的驗收條件，起草或正規化需求文件。使用呼叫者選定的範本與目的地，保留假設與來源權威性。

本套件適用於有限範圍的需求探索，或描述利害關係人需要、目標、業務規則與驗收條件的需求文件。依請求選擇要交付的產物，不從輸入格式推定。若明確指定的技能與產物要求衝突，先解決衝突，以免起草錯誤文件。

公開操作為 `explore`、`draft` 和 `normalize`。範圍明確但尚未釐清的需要可選 [explore](../../../src/skills/requirement-author/references/explore.md)，起草前無須強制執行。已接受的輸入可直接起草或正規化。起草或正規化時閱讀[編寫方法](../../../src/skills/requirement-author/references/authoring.md)。呼叫者未指定目標範本時使用[預設需求範本](../../../src/skills/requirement-author/references/requirement-template.md)。範本提供一般文字指引，無機器結構描述或強制紀錄格式的效力。選用的[呈現指引](../../../src/skills/requirement-author/references/requirement-guide.md)涵蓋命名與圖表。

呼叫者提供範圍、來源、適用的目標規則及選定的範本或輸出目的地。未指定目的地時在對話中回傳草稿。使用選配知識時遵循[已驗證資源協定](../../../src/skills/requirement-author/references/knowledge.md)與操作允許清單。未涵蓋的部分視為不可用，不回頭取用來源。本套件沒有設定、儲存區、工具、必要技能相依性或強制程式執行環境。

如實記載事實、提案與不確定性。編寫文件不授予利害關係人核准或實作權限，也不構成已執行的驗收證據或符合性判定。除非另有要求的成果需要，否則不增加規格、情境設計或問題框架階段。

較廣泛的 PRD、Feature 和一般需求文件沿用這些操作。若要求專門的 Story 規劃、起草、正規化，或審查整份 Story 或指定驗收條件的需求，可獨立考慮可用的 `user-story-author`。使用前無須執行 requirement-author 操作，此處既有操作仍可用。測試設計有自己的負責人，不強制交接。

此處可透過領域探索釐清詞彙與業務規則。情境或聚合責任、狀態或不變條件歸屬的決定交由領域模型設計負責。相依性、連接埠或技術機制交由軟體架構負責。只點明具體缺少的決策。包含 GWT 在內的可觀察範例都是有效需求內容，無須測試設計。

區分探索需求的範例與持續維護跨操作歷程的行為情境。前者保留在需求中，後者由 `spec-author` 負責，可在驗收條件中以情境識別碼參照。程式碼與執行紀錄能佐證現行行為，不能代表利害關係人的要求或已接受的意圖。保留其修訂版本、方法與不確定性。只有需要該項獨立成果時，才將要求的歷程目標、既有來源與識別碼及交付範圍交給該負責人。尊重明確指定的技能，切換前先解決輸出要求的衝突。已可完成的需求任務不另加規格階段。

所有公開需求輸出，包括選入 Issue 的探索摘要，都**必須**遵守[強制公開需求界線](../../../src/skills/requirement-author/references/authoring.md#mandatory-public-requirement-boundary)。執行授權與交接使用工作流程機制，絕不得放進 Issue 欄位或留言。此規則不強制使用特定工作流程產品。
