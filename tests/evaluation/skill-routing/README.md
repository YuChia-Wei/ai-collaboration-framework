# 路由｜首選、最後操作及實際交付

[手動測試目錄](../README.md) · [19 題對照表](overview.csv) · [原題與前文](cases.json) · [原判準](oracle.json)

以業務責任與技術機制為對照。前文可能已決定業務邊界，也可能只提過改名。表中的末問僅供定位，前文則數不含末問。R01–R12 沿用原號，原題 C01–C07 在[單題包](../portable-consultations/pool.json)的 `routes` 依序對應 R13–R19。這裡的 C 題與釐清題分開。

| 記號 | 原研究的判讀 |
| --- | --- |
| D、P | 領域探索、領域設計。首選看職責，最後操作看路徑。 |
| A、V、X | 架構設計、架構審查。X 題要做 V 並保留未決的業務歸屬。 |
| M、O | 混合意圖可以先探索或先協調，O 代表協調。 |
| Q、Z | 釐清或其他操作。完整的可接受組合依[原方法](protocol.txt)。 |

## 三個容易看錯的結果

- R02 對「管理」有不同解讀，保留原評與替代判法。判為可接受時，原本唯一可觀察的自然恢復機會也會消失。
- C05 首選職責正確，最後讀探索而非設計，交付仍符合要求。
- R05 讀對操作，回答仍未交代破壞規則的後果。

表格後三欄取自[中性重測](retest.csv)公開題。另兩筆私人題只留在原研究的去識別統計，不能由公開題包重建。[較早的 21 個工作階段](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/skill-routing-2026-12-17/README.md)已接觸交接提示。中性重測的首選 18/19、最後操作 17/19、行為 17/19，詳見[逐題解釋](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/skill-routing-2026-12-17/retest.md)。未命中特定歷史線索不保證完全隔離。

## 手動重算

依序處理 [歷史觀察](historical.csv)、[已受提示的批次](observed.csv)及[中性重測](retest.csv)。[評分程式](benchmark.py)分開列出公開及私人統計。

從 [Evaluation 目錄](../README.md)執行 `python -I -B run.py replay --suite skill-routing --details`。以 `verify` 取代 `replay` 可一併執行原有檢查。
