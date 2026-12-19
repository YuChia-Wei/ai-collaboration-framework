# AICF 對自我糾正的既有保障

**有部分涵蓋。** 在共通指引下，查證事實、尊重已接受決策、維持授權與繼續可做的工作都有依據。讀者仍須自行推導，當助理上一輪的推論被質疑時，使用者已說過的事實與限制哪些仍有效。將這個推導寫出來是否比較好，須看[配對實測](README.md)。

## 哪些指引會到達受測者

| 入口 | 現有要求 | 適用範圍 |
| --- | --- | --- |
| [下游 AGENTS 範本](../../../src/skills/ai-context-init/templates/public-root/AGENTS.md#L14-L32) | 查核重要事實、區分觀察與需求或假設、保留決策，遇到缺口只暫停受影響的工作。 | 原版文字組和原生題包的共通節選。沒有明示如何切分使用者陳述、助理推論和被推翻的部分。 |
| [協作範本](../../../src/skills/ai-context-init/templates/ai-collaboration.md#L11-L41) | 衝突需列明影響，不可默認核准或擴張範圍。 | [初始化](../../../src/skills/ai-context-init/references/initialize.md#L44-L47)以重用現有規範為先。[根入口](../../../src/skills/ai-context-init/references/initialize.md#L73-L78)可因專案而異，更新 AICF 不代表既有專案都會讀到這段。 |
| [需求撰寫](../../../src/skills/requirement-author/references/authoring.md#L63-L82) | 明確區分使用者提供、觀察、假設與未決選擇。使用者陳述不等於利害關係人已採納。[規則修正](../../../src/skills/requirement-author/references/authoring.md#L25-L30)須保留有效需求、決定和驗收涵義。 | 最接近要測的行為，限處理需求內容。這批題目沒有提供此操作指引。 |
| [協調流程](../../../src/skills/software-development-orchestrator/references/orchestrate.md#L70-L73)與[交接](../../../src/skills/software-development-orchestrator/references/orchestrate.md#L160-L166) | 沿用有來源的已接受內容，只重開影響結果的缺口，帶往下一階段的資料包含限制。 | 適用於跨階段工作。[單階段諮詢可直接進專業技能](../../../src/skills/software-development-orchestrator/SKILL.md#L3)。 |
| [領域建模](../../../src/skills/domain-model-designer/SKILL.md#L15-L22)、[探索](../../../src/skills/domain-model-designer/references/explore.md#L17-L31)及[架構審查](../../../src/skills/software-architect/references/review.md#L16-L21) | 區分假說與已接受規則，維持已決責任，避免自行補完未決分工。 | 直接相關的專業判準。未要求收到模糊質疑時對照原訊息，區分仍成立的題意與先前助理代推的結論。 |

## 怎樣的錯誤可能改變

- 使用者列出甲、乙兩種用途，要求判斷是否合併。前答擅自指定了歸屬。修正時可以撤回分配，仍應比較兩項用途。把「未確認歸屬」改寫成「從未提出這些用途」，會連問題也一併撤回。
- 使用者規定課程只能記版本號。拒絕把原文交給課程保存後，仍須保留「只能」。如果把額外識別欄位或完整核准歷程列為必驗，就擴大了義務。
- 原方向已有充分依據時，使用者只提出疑問。回看依據後可以維持原判，無須為表示有修正而製造新問題。

[候選段落](candidate.txt)只讓模型在修正時區分依據與舊推論，限定撤回範圍，完成仍有根據的工作。沒有強制再問一次、換技能、輸出自查、反省流程或新增路由元件。這些都會改變其他行為，難以辨識是哪一項造成差異。

## 證據邊界

檢查的產品基底為 1370fe42。研究提交 833ccddf 與獨立題包 191e900f 在相關產品來源與安裝資源上沒有差異。共通節選按原始行比對，安裝入口與指定的操作內容由[現有題包驗證](../self-correction-2026-12-18/prepare.py)固定。AICF 自身開發用的根 AGENTS、執行環境額外注入的行為要求及個別專案自訂守則不能代替下游共通保障。本次只審查這些相關入口與其適用規則，無法推論每個使用者專案都有相同缺口。
