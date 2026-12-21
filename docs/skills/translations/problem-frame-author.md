# 問題框架編寫｜problem-frame-author 繁中譯本

[英文原文](../../../src/skills/problem-frame-author/SKILL.md) · [使用說明](../problem-frame-author.md) · [技能目錄](../README.md)

> 本頁翻譯 `problem-frame-author@0.1.1` 的完整入口，執行以英文原文為準。文內連結指向原套件資源。

<!-- source-sha256: 29f1e57bf543b1c0e2212ec51c6a1b96208073b202765a819ffa2004663fe817 -->

**技能描述**　實驗功能，安裝時須明確選取。依選定意圖與觀察，撰寫或審查一個範圍明確的受命行為問題框架，保留不確定性，並依選定的 CBF 用途建立或讀取精確版本的 CBF 快照。

使用這項實驗能力時，須在完整安裝選擇中明確選取 `problem-frame-author`。一般預設組合不包含它。既有明確選擇可保留此技能，安裝不代表方法已獲接受或已執行。明確選用的要求適用於安裝。安裝後，既有專案決定或本次任務的 CBF／問題框架用途就足以使用此技能，不要再問技能名稱或重複要求核准選擇。寫入快照仍須具備該操作既有的目標寫入權限。

依[編寫方法](../../../src/skills/problem-frame-author/references/authoring.md)使用 `draft` 或 `review-draft`。這些指令操作只需選定的證據和能讀取指令的工具。從呼叫者的使用案例及期望產物開始，無須強制指定工作流程、程式語言或測試框架。缺少的意圖維持未知。

使用 `review-draft` 回饋所選框架的意義、界線與完整度。完整的準則與證據評估或執行時符合性結論是另一項成果，交由選定的符合性能力負責。一般需求不會只因提到命令就成為問題框架。

明確選用 `problem-frame.cbf@1.0.0` 時，本套件一併負責[格式](../../../src/skills/problem-frame-author/references/format.md)、[結構描述](../../../src/skills/problem-frame-author/schemas/cbf-record-v1.schema.json)、產生器、讀取器、結構驗證器與精確版本處理。[操作說明](../../../src/skills/problem-frame-author/references/operations.md)定義 `explain`、`create`、`inspect`、`validate`、`render` 和公開的結構結果。只有使用工具時才適用工具先決條件與[設定](../../../src/skills/problem-frame-author/references/configuration.md)。`create` 保存呼叫者提供且具有新識別碼的快照，不提供覆寫、隱性分配識別碼或遷移。已安裝來源入口無法證明工具在呼叫者環境中成功執行過。

[範例](../../../src/skills/problem-frame-author/references/example.md)展示暫定意圖與無法涵蓋的執行時驗證。只在單純呈現結果時使用宣告的[檢視範本](../../../src/skills/problem-frame-author/templates/cbf.md)。範本不限制外部格式的編寫。保留明確選用的外部範本章節，回報該格式無法表達的內容。

結構、語意審查、預期行為核准與執行時符合性是不同成果。結構結果無法核准其來源標籤。按準則進行語意或執行時評估時，選定實際審查者與目標證據，不隱含選用任何相依套件。舊版 YAML 與 SWF 維持原狀，仍不支援機器處理，但可依選定範圍解讀語意。
