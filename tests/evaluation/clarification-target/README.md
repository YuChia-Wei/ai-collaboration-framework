# 三版釐清｜必要決定與同詞對照

[手動入口](../README.md) · [題目](cases.json) · [判準](judge.json) · [候選文字](candidate.txt) · [原表](observations.csv) · [agy 補測](agy/observations.csv)

依序執行[原判讀](score.py)、[替代判讀](secondary.py)、[另一介面的文字測試](agy/score.py)與[移除相近題後的重算](recount.py)。兩批共用的首問及附件見[題目對照](../intent-clarification/README.md)。

**啟動記憶更正**　兩版 54/54 及三版 81/81 個 Codex 工作階段事後都查到歷史線索。原先的檢查無法排除這些提示。兩批及其重算都不能作為獨立盲測。原表不回填，保留[更正說明](isolation-update.md)。agy 另列 60 輪，續答完整交付 11/24 與修正範圍研究的 24 對無關。

從 [Evaluation 目錄](../README.md)執行 `python -I -B run.py replay --suite clarification-target --details`。以 `verify` 取代 `replay` 可一併執行原有檢查。
