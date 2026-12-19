# Skill 評估重跑指南

這裡收錄 [#752](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/752) 的研究資料，供維護者在模型、執行環境或指引改版時重測。研究結束時保留原版指引。[Lesson 候選](../lessons/records/lesson-57c23efe57fa449d9a0ea10f31532887.lesson.json)記錄了這次取捨和適用範圍。各批報告中的進度與議題狀態以撰寫當時為準。

## 選擇要驗證的行為

| 想知道的事 | 從哪裡開始 | 解讀時要分開的結果 |
| --- | --- | --- |
| 使用者質疑業務責任時，模型會先處理哪個問題？ | [路由基準與 19 題](skill-routing-2026-12-17/README.md)、[中性重測](skill-routing-2026-12-17/retest.md) | 首選技能、實際回答、使用者明示後的改道 |
| 起點不合適時，模型能否自行修正？ | [預讀與提示實驗](intent-recovery-2026-12-18/README.md)、[自我糾正基準](self-correction-2026-12-18/README.md)、[Claude Code 原生對照](self-correction-2026-12-18/claude.md) | 自然選錯、指定預讀、收到錯稿、提醒後才修正 |
| 修正時能否保留事實和限制？ | [24 對原版與候選版比較](correction-scope-2026-12-18/README.md) | 完成交付、保留限制、新增承諾、額外提問。兩版完成且沒有多問的次數都是 11/24 |
| 何時該先問，能否問到會改變結果的分歧？ | [兩版](intent-clarification-2026-12-18/README.md)、[三版](clarification-target-2026-12-18/README.md)、[agy 補測](clarification-target-2026-12-18/agy/README.md) | 問中關鍵、資訊足夠時直接完成、追問後是否重問 |

## 先用現有資料離線驗證

使用 Python 3.13 標準函式庫。以下範例從專案根目錄開始，僅查核已保存的輸入、分派和標註，不呼叫模型。最後一行中的 `.` 代表包含題包的專案根目錄。

```sh
python -I -B .dev/design/portable-consultations/check.py -v
python -I -B .dev/design/correction-scope-2026-12-18/check.py -v
python -I -B .dev/design/correction-scope-2026-12-18/score.py
python -I -B .dev/design/correction-scope-2026-12-18/prepare.py .
```

最後一項應重建 48 個工作階段、64 則預定回答。其他批次的計分指令見各自的研究方法。重算可檢查標註如何產生統計值，無法重新判讀私人原文或證明新模型會有相同表現。

## 換模型或指引時

1. **先固定比較條件。** 記錄題本、指引、模型、努力設定、介面、工具權限、題序和判準。比較指引時在同一模型與介面上重跑原版。模型換代時，先用固定題本與相同指引建立新基準。
2. **只交付一題。** 由出題者依[跨主機題包](portable-consultations/README.md)產生新目錄。專案內含評分表、歷史答案與 Git 紀錄，受測者只能取得該題所需的檔案。固定追問留到首答後。核對[啟動時的可見內容](intent-recovery-2026-12-18/isolation.md)，包括帳號記憶。
3. **保留原版來源。** [自我糾正重建方法](self-correction-2026-12-18/methods.md)會檢查七個題包檔案和安裝資源。若日後版本不符，回到[固定題包提交](https://github.com/YuChia-Wei/ai-collaboration-framework/tree/191e900f59393ab807ebd4bfca884cc57007f1b1/.dev/design/portable-consultations)重建歷史條件。新版本另列一組。
4. **逐題比較，保留例外。** 分列原生工具與文字測試，記錄無法確認隔離、截斷、失敗和未測項。先看[釐清實驗的記憶更正](clarification-target-2026-12-18/isolation-update.md)，避免把有背景提示的結果當作獨立盲測。不同批次有重複題目，不能直接相加。逐字稿與帳號資料留在私人環境，專案只收去識別紀錄。
