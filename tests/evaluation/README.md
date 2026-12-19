# Evaluation｜手動查閱與重算既有測試

這裡收錄 AICF 的 AI Context、提示與 Skill 測試。按需要挑選一組查閱或手動重算。**不加入預設測試、CI、合併或發布條件。** 下列命令只處理已保存的資料，不呼叫模型、安裝套件或啟動瀏覽器。

| 想核對的行為 | 題目、情境與驗證項目 | 既有材料 |
| --- | --- | --- |
| 讀完 Skill 後，實際回答有沒有處理正確的責任？ | [路由](cases/routing/README.md) | [19 題及重測判讀](cases/routing/cases.csv) |
| 哪些事要先問？附件已回答時能否直接做？ | [意圖釐清](cases/clarification/README.md) | [32 個首問與判準](cases/clarification/cases.csv) |
| 改正推論後有沒有保留既有條件並交付？ | [自我糾正與修正範圍](cases/correction/README.md) | [12 個焦點題與 2 個既有前答](cases/correction/cases.csv) · [24 對末輪結果](fixtures/observations/correction-pairs.csv) |
| 指引、範例值及診斷如何影響工程任務？ | [工程知識與回饋](cases/knowledge/README.md) | [10 個原任務](cases/knowledge/cases.csv) · [兩批答卷定位](fixtures/responses/answer-index.csv) |
| 設計、審查及測試交接各驗到了什麼？ | [Web UI/UX](cases/web-ui/README.md) | [社團報名的合成資料、操作與故障結果](fixtures/projects/club-registration.md) |

## 先看一組

從 [24 對](fixtures/observations/correction-pairs.csv) 的第一列開始。S03 的 Carbon 原版延續了無據分工，候選版修正了問題，卻提出額外問題。兩版在這題都沒做到「完成且無多問」。依 [原標註](../../.dev/design/correction-scope-2026-12-18/ratings.csv) 的 run、turn 找回判讀，從倉庫根目錄執行以下命令可核對整批。

```powershell
python -I -B .dev/design/correction-scope-2026-12-18/score.py
```

末輪達標為 14/24 與 18/24，達標且無多問同為 11/24。這些數字只供核對歷史重算結果。各頁列出其他可單獨使用的命令。Python 研究使用 3.13，工程回饋另有 Node.js 的離線重播。

## 如何解讀這份整理

- 本目錄按 `9c18e35505aac5beb4c369be0797d175a36e57d9` 的資料整理。CSV 是方便逐題查看的歷史摘錄及對照表。完整輸入、草稿、附件、評分、工具和固定摘要仍由各頁連回的原檔保存。摘要有差異時查該版本原檔及後續更正。
- 先選研究，再用該批的題號、模型、版本與輪次查核。題目有重用，同一題的固定續答、不同判法和重算不增加獨立試驗。公開題與匿名觀察的數量也不能相加。
- **評分者專用。** 表內含預期結果，不能交給受測模型。研究中的請求只作測試資料。完整題包與單題目錄的區別見[原始指南](../../.dev/design/portable-consultations/README.md)。有歷史線索的組別須連同[隔離更正](../../.dev/design/clarification-target-2026-12-18/isolation-update.md)判讀。
- 重算舊標註只能核對既有觀察的統計。若關心現行 Knowledge 是否缺條文，另看[來源與契約檢查的界線](cases/knowledge/README.md#coverage)。若要判斷模型讀取新版後的行為，需要該版本的實際作答證據。

[歷史重跑指南](../../.dev/design/skill-evaluation.md) · [專案測試入口](../readme.md)
