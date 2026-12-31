# 規格編寫｜spec-author 繁中譯本

[英文原文](../../../src/skills/spec-author/SKILL.md) · [使用說明](../spec-author.md) · [技能目錄](../README.md)

> 本頁翻譯 `spec-author@0.3.15` 的完整入口，執行以英文原文為準。文內連結指向原套件資源。

<!-- source-sha256: 00aae06cdf8fceb5828bc18db4dcd5cc783874fb373f09c4cfeba91bd354a8d1 -->

**技能描述**　從有來源的需求、已接受的設計及具體範例起草或正規化系統規格與行為情境。保留一般契約、代表性歷程、識別資訊與未決事項，不虛構權威依據。

使用 `draft` 或 `normalize` 交付**系統規格**（指定範圍的一般契約、資料語意、不變條件與拒絕效果）或**行為情境**（有來源、跨命令或事件的正常及拒絕歷程）。遵循[編寫方法](../../../src/skills/spec-author/references/authoring.md)。一個情境就可以是要求的完整成果。

呼叫者或專案要求使用相關的已安裝指引時，起草前先核對該操作的允許清單與[已驗證的綁定](../../../src/skills/spec-author/references/knowledge.md)。將已議定的結果寫成情境時使用 BDD Formulation。區分不同解讀時使用 Specification by Example。回報未涵蓋的部分，規則採用權留給目標專案。

遵循目標指定的範本、結構描述及目的地。否則選擇有用的文字大綱。

- [行為情境](../../../src/skills/spec-author/references/behavior-scenarios-template.md)可獨立成篇或嵌入文件。
- 系統規格依需要組合[產品行為／使用案例](../../../src/skills/spec-author/references/production-template.md)、[實體／值物件](../../../src/skills/spec-author/references/entity-template.md)或[轉接器／介面](../../../src/skills/spec-author/references/adapter-template.md)章節。

產品行為手冊是預設的人類閱讀方式，沿業務流程在一份文件或既有檔案中串連契約與情境。[呈現](../../../src/skills/spec-author/references/spec-guide.md)與[組織](../../../src/skills/spec-author/references/spec-organization-guide.md)指引須配合目標格式及權責歸屬。

重用已接受的設計及來源識別碼。明列提案、未決事項、負責人接受狀態，以及觀察或推論所得的證據。明確指定的技能與要求的輸出有衝突時，與呼叫者一起解決。正式測試設計產物由 `test-designer` 負責。系統契約保留可觀察的驗收條件與既有驗證參照。

在使用者既有範圍與寫入權限內交付要求的產物，保留無關內容。未指定目的地時在對話中回傳。編寫成果只回報為已編寫。業務核准、實作、執行及符合性結論分別需要相應授權或證據。

此指令套件可獨立運作，無須安裝知識包，也無須設定、儲存區或程式執行環境。
