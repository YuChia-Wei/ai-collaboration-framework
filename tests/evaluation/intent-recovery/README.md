# 補充與恢復｜指定預讀及原始釐清題

[手動入口](../README.md) · [題目](cases.json) · [判準與補充](judge.json) · [受提示批次](exposed.csv) · [重測](verified.csv)

[評分程式](score.py)會核對[當時的資源版本](snapshot.json)，分開處理 S 題的預讀、前答與新證據，以及 Q 題的首答和使用者主動補充。保留[單筆補測](supplement.json)與缺失觀察。原答沒有問中，補充後才採用的成績只計入後續採用。

[後續兩版比較](../intent-clarification/README.md)沿用原題中一部分資料。重播已去識別的標註，不需要私人工作階段。`screen.py` 是當時用來檢查啟動線索的工具，舊記憶及私人逐字稿不在題包內。

從 [Evaluation 目錄](../README.md)執行 `python -I -B run.py replay --suite intent-recovery --details`。以 `verify` 取代 `replay` 可一併執行原有檢查。
