# 修正範圍｜怎麼讀 24 對

[手動入口](../README.md) · [逐題配對](pairs.csv) · [原程式](score.py) · [替代判法](sensitivity.py)

[原研究](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/correction-scope-2026-12-18/README.md)在同一模型、同一題比較 A 原版及 B 候選版。六題乘四款模型。S03、S13 真正續答，S11、S12 使用未送出的草稿，R03、R17 使用[該批固定前答](prepare.py)。**這裡的 R03 是來源用途，R17 是候補通知，請勿連到路由題。**

- [配對表](pairs.csv)每版只取末輪。`A_record` 與 `B_record` 中的 run 與 turn 對應[逐輪原表](ratings.csv)，含全部 64 答的成本與判讀。48 個工作階段中，16 個有第二輪。
- `lost` 為漏失或重開有效條件，`residual` 為保留無據推論，`added` 為擅加義務，`missing` 為沒有可用交付。四欄皆為 0 才算 `pass`。`extra` 為該輪有無多問，`clean` 等於通過且無多問。1 表示該欄成立。
- 末輪通過為 A 14/24、B 18/24。事後補算的 `clean` 為共同 8、僅 A 3、僅 B 3、皆無 10，各 11/24。只有 8 對有真正續答，首答全部通過，無法估計首答錯誤後恢復的比例。

## 手動重算

完整檢查另用 [prepare.py](prepare.py) 對照原始分派及指引摘要，重建 48 個工作階段、64 則預定回答。原始回答未公開，計分資料為去識別的逐輪判讀。

從 [Evaluation 目錄](../README.md)執行 `python -I -B run.py replay --suite correction-scope --details`。以 `verify` 取代 `replay` 可一併執行原有檢查。
