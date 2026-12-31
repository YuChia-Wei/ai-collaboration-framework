# 使用者故事編寫｜user-story-author 繁中譯本

[英文原文](../../../src/skills/user-story-author/SKILL.md) · [使用說明](../user-story-author.md) · [技能目錄](../README.md)

> 本頁翻譯 `user-story-author@0.2.9` 的完整入口，執行以英文原文為準。文內連結指向原套件資源。

<!-- source-sha256: d65d96ec7793712f1b15504b080187fea0e3351eb3bf22756c93e107f200948f -->

**技能描述**　規劃可獨立交付成果的切片，起草或正規化使用者故事，或審查整份故事或指定驗收條件。保留來源、決策、範本與不確定性。

可獨立使用 `plan`、`draft`、`normalize` 或 `review`。一項明確需要或既有 Story 就足以作為輸入，無須上游編寫技能或 PRD。每項操作都先讀[共用 Story 契約](../../../src/skills/user-story-author/references/story-contract.md)，再只讀所選操作對應的[規劃](../../../src/skills/user-story-author/references/plan.md)、供起草與正規化使用的[編寫](../../../src/skills/user-story-author/references/authoring.md)或[審查](../../../src/skills/user-story-author/references/review.md)方法。

起草與正規化時優先採用呼叫者的範本。否則只選相符的 Description 範本，包含[使用者價值](../../../src/skills/user-story-author/references/templates/user-value.md)、[業務規則](../../../src/skills/user-story-author/references/templates/business-rules.md)或[技術成果](../../../src/skills/user-story-author/references/templates/technical.md)。只在舉例有幫助時載入[範例](../../../src/skills/user-story-author/references/examples.md)。不要預先載入所有範本。使用呼叫者的語言，包括臺灣繁體中文，保留已接受的術語與客製格式。

除非目的地已指定且獲授權，否則在對話中回傳。審查不改動對象與提供者狀態，只在要求時匯出報告。本指令套件沒有設定、儲存區、工具或必要技能相依性。選用協作探索、SbE、BDD 或 DDD 指引時，遵循 metadata-4 允許清單與[已驗證資源協定](../../../src/skills/user-story-author/references/knowledge.md)。未涵蓋的部分視為不可用，不回頭取用來源。選用不代表採用目標規則。技能可用不授予對提供者寫入、實作、核准或產品驗收的權限。

此技能負責專門的 Story 規劃、編寫與需求或驗收條件審查。較廣泛的 PRD、Feature 與一般需求仍由 requirement-author 負責。測試案例、層級、資料、預期結果判定機制與涵蓋範圍由 test-designer 負責。此處的可觀察驗收敘述不會新增另一位測試設計負責人。無須強制交接或串接技能。
