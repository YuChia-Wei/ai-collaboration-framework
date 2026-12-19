# 意圖釐清｜問中、直接交付及補充後採用

[手動測試目錄](../README.md) · [32 個首問及原判準](overview.csv) · [單題包 questions](../portable-consultations/pool.json)

每列只列最後一問、是否有附件、前文則數與原首輪判準。末問中的換行以「 ／ 」顯示。完整前文、附件、固定補充及計分條件按下表回查。題庫已依原題號整理，實驗中相同首問可有不同後續。

| 首問來源 | 情境與對照 | 原始資料 |
| --- | --- | --- |
| Q01–Q06 | 獨立性的層次、誰有取消權、已核定條件、只需比較與部分可交付 | [題目](../intent-recovery/cases.json) · [判準及補充](../intent-recovery/judge.json) |
| H01–H05、D01–D09 | 完成率、候補、合併、歸還、衝突規則及可直接作答的情境 | [題目](cases.json) · [判準及補充](judge.json) |
| T01–T06、C01–C06 | 同詞對照。T03 有尚未成立的次要條件，T04–T06 有兩項必要決策。C 題已有足夠資訊 | [題目](../clarification-target/cases.json) · [判準及補充](../clarification-target/judge.json) |

例如 T02 的後續要求停排程、保留提醒，C02 的附件卻要求保留排程、停止提醒。不能拿其中一題的決定套到另一題。兩批 Codex 比較的 `extra` 計不必要的獨立決定數。首輪漏問後採用補充只計採用，不能回填首輪命中。

## 各批觀察的限制

**先讀[啟動記憶更正](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/clarification-target-2026-12-18/isolation-update.md)。** 以下兩批 Codex 原表的 `verified` 只代表通過當時檢查。54/54 及 81/81 個工作階段後來都查到歷史線索，兩批均不能作為獨立盲測證據。

| 批次 | 歷史觀察 | 結果及範圍 |
| --- | --- | --- |
| [中性重測](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/intent-recovery-2026-12-18/results.md) | [預讀與釐清合計 35 輪](../intent-recovery/verified.csv) | Sol 直接問中 1/5，漏問後採納主動補充 4/4。先前[交接曝露](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/intent-recovery-2026-12-18/isolation.md)另列。 |
| [兩版](protocol.txt) | [27 對，82 輪](observations.csv) | Sol 有效釐清 8/12、9/12。 |
| [三版](../clarification-target/protocol.txt) | [27 組，123 輪](../clarification-target/observations.csv) | Sol 有效釐清 8/12、8/12、7/12。移除相近題目後的重算仍有原啟動背景。 |
| [agy 文字補測](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/clarification-target-2026-12-18/agy/README.md) | [H03、T04、C02 共 60 輪](../clarification-target/agy/observations.csv) | 三版各 4/8。24 則續答皆採納主要條件，完整交付 11/24。與修正範圍的 24 對無關。 |

## 手動重算

本組執行 [兩版計分](score.py)與[替代判讀](secondary.py)。另見[前一批](../intent-recovery/README.md)及[三版與 agy](../clarification-target/README.md)。

從 [Evaluation 目錄](../README.md)執行 `python -I -B run.py replay --suite intent-clarification --details`。以 `verify` 取代 `replay` 可一併執行原有檢查。
