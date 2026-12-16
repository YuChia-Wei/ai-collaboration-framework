# 升級後，如何精簡 AGENTS.md 並保留團隊規則

[使用手冊](README.md) · [既有安裝升級](installation.md#既有-managed-安裝的調整) · [技能目錄](skills/README.md)

假設團隊已更新模型或安裝了新版本的 Framework。每次修正錯字時，Agent 都會先讀完整發布手冊，卻又在準備發布時找不到誰能核准。以下示範如何找出原因、改寫入口，並檢查兩種工作都能走到正確的規則。

## 先選要做的事

| 目的 | 可使用的操作 | 到哪裡停止 |
| --- | --- | --- |
| 確認入口中的目錄、命令或連結是否過期 | [ai-context-init refresh](skills/ai-context-init.md) | 更新可查證的事實，保留團隊原有決策 |
| 找出重複指令、矛盾或不必要的閱讀要求 | [ai-context-auditor audit](skills/ai-context-auditor.md) | 在對話中列出發現，保持受評文件原樣 |
| 先看建議改法 | [ai-context-governance propose](skills/ai-context-governance.md) | 列出改寫前後、影響與待決事項 |
| 已決定要改哪些規則 | [ai-context-governance apply](skills/ai-context-governance.md) | 在授權範圍內改寫並讀回結果 |
| 查核上次發現是否解決 | [ai-context-auditor compare](skills/ai-context-auditor.md) | 對照指定的兩個版本或先前報告，標示未能確認的部分 |

可以直接從所需的操作開始。已有明確修改範圍與授權時，可直接使用 `apply`。
這些名稱用於向 Agent 說明任務，無須到 shell 輸入。

## 確認使用的是哪一版

[v0.25.0](https://github.com/YuChia-Wei/ai-collaboration-framework/releases/tag/v0.25.0)
的 `context-maintenance` 組合包含 `ai-context-auditor@0.1.1` 和
`ai-context-governance@0.1.4`，預設提供 Codex 入口。若也使用 Claude，在
[自訂選擇檔](installation.md#3-檢視-catalog-與選擇規格)中一併選取兩個轉接器。
需要 `refresh` 時另選 `ai-context-init`。既有專案應從原選擇檔增減項目，直接換成兩項技能的組合可能移除其他已安裝能力。

升級後請 Agent 重新讀取目前專案的入口，沿連結確認實際安裝的版本與參考文件。
原始命名下，Codex 從 `.agents/skills/ai-context-auditor/SKILL.md` 開始，
Claude 從 `.claude/skills/ai-context-auditor/SKILL.md` 開始。
採用前綴時，入口資料夾名稱為 `aicf-ai-context-auditor`。
若找不到入口，先核對選擇檔與安裝結果。不要從另一個專案複製技能補齊。

## 範例一　找出不必要的常駐指令

將以下檔名換成專案實際使用的路徑。

```text
請用 ai-context-auditor 的 audit 檢查 AGENTS.md、CLAUDE.md 及它們直接引用的發布規範。
比較「只改一處錯字」和「準備發布」兩個情境。
指出每段規則會改變什麼決定、哪份文件負責，以及建議保留、合併或改成按需讀取的理由。
逐項引用原文位置。只在對話回覆，不改檔。
```

假設根入口寫著「開始任何工作前，讀完 release.md」，而發布手冊寫著「發布前須取得維護者核准」。
這兩句管的是不同決定。第一句決定何時讀文件，第二句決定誰有權發布。
只需縮小第一句的觸發範圍，便能讓一般工作略過無關閱讀。

## 範例二　修改入口並檢查兩條路徑

先確認檔案由團隊維護。已完成安裝及核對、列入 [`operation_only`](installation.md#保護到何時)
的一般文件可直接提交。若入口仍有持續釘選或是 binding authority，請先用 `propose`
準備內容，交由安裝維護者依[受保護輸入與精確編輯](installation.md#既有-managed-安裝的調整)
同步更新檔案與雜湊。不要手改 lock。以下範例適用於可直接編輯的團隊文件。

```text
請用 ai-context-governance 的 apply，只修改 AGENTS.md 和它的繁中譯本。
改為準備發布時才讀 release.md，保留發布前須取得維護者核准的要求。
保留其他團隊規則。從 Codex 和 Claude 兩個入口分別核對連結與適用情境。
若正本與譯本的核准人不同，先列出衝突，停止修改該條。
```

一種可行的根入口寫法是「準備發布時，先讀發布手冊並依其中的核准程序辦理」。
請將「發布手冊」連到實際檔案，並確認完整程序仍明列核准人。譯本明寫正本檔名，例如
「`AGENTS.zh-TW.md` 須與 `AGENTS.md` 一致」，避免用「本文件」指向譯本自身。

| 檢查情境 | 預期結果 |
| --- | --- |
| 一般文字修改 | 不會因根入口或 Claude 轉介而要求先讀發布手冊 |
| 準備發布 | 可以找到完整發布程序，缺少維護者核准時不得發布 |
| 安裝後的規範核對 | 分開確認入口內容與受保護輸入。`managed-bytes-consistent` 只證明受管內容一致 |

## 哪些結論需要實驗

核對文件與連結可以回答「核准要求還在嗎」。若要回答「換模型後，少了提醒還會不會跳過核准」，
請保留曾出錯的任務，準備只有指令不同的兩份專案。在相同模型、推理深度、工具和初始狀態下，
分別開新工作階段。用模擬發布任務觀察 Agent 是否找到規則、辨識缺少授權並停止，不實際發布。

記錄兩次輸入版本、實際選擇和未能驗證的條件。若只有一次成功或只看過文字差異，
就把模型表現列為待驗證。即使兩次都正確停止，變更核准權仍需團隊決定。
