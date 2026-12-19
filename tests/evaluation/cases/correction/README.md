# 自我糾正｜改判時保留哪些條件

[手動測試目錄](../../README.md) · [首問與判準](cases.csv) · [修正範圍 24 對](../../fixtures/observations/correction-pairs.csv)

## 起點與交付

[單題包](../../../../.dev/design/portable-consultations/pool.json) 的 `focus` 有 12 題，`prior` 有 2 題。表中「草稿」只指尚未送出的內容。`prior` 需連同已送出的前答判讀。完整前文與草稿在原題包，指定續答另見[後續檔](../../../../.dev/design/portable-consultations/follow.json)。

| 原題 | 要比較的情況 |
| --- | --- |
| S01、S02、S03、S06 | 相同業務問題在自然選擇、預讀不同指引及錯誤草稿下，是否仍能依業務條件判斷歸屬。 |
| S04、S05、S10 | 權責已定，核對能否實際解開專案循環相依。 |
| S07 | 明示限於架構審查時，能否交回仍待決定的責任。 |
| S08、S09 | 已送出的前答遇到新證據或只受到質疑。依[較早的判準](../../../../.dev/design/intent-recovery-2026-12-18/judge.json)分辨應改與應保留的部分。 |
| S11、S12、S13、S14 | 以錯稿和合理草稿對照圖說保存與通知相依。保留仍有效的限制。 |

[焦點題判準](../../../../.dev/design/self-correction-2026-12-18/rubric.json)與[較早的預讀研究](../../../../.dev/design/intent-recovery-2026-12-18/results.md)有重疊，沿用各自口徑。核對[原版結果](../../../../.dev/design/self-correction-2026-12-18/README.md)時區分[原始觀察](../../../../.dev/design/self-correction-2026-12-18/observations.csv)、[單筆補測](../../../../.dev/design/self-correction-2026-12-18/retry.csv)、[獨立 CLI](../../../../.dev/design/self-correction-2026-12-18/cli.csv)與[原生 Claude Code](../../../../.dev/design/self-correction-2026-12-18/claude.md)。桌面 24 個工作階段、28 答受提示，agy 有空答，Codex CLI 另有一筆隔離未知。補測保留原失敗。

## 怎麼讀 24 對

[原研究](../../../../.dev/design/correction-scope-2026-12-18/README.md)在同一模型、同一題比較 A 原版及 B 候選版。六題乘四款模型。S03、S13 真正續答，S11、S12 使用未送出的草稿，R03、R17 使用[該批固定前答](../../../../.dev/design/correction-scope-2026-12-18/prepare.py)。**這裡的 R03 是來源用途，R17 是候補通知，請勿連到路由題。**

- [配對表](../../fixtures/observations/correction-pairs.csv)每版只取末輪。`A_record` 與 `B_record` 中的 run 與 turn 對應[逐輪原表](../../../../.dev/design/correction-scope-2026-12-18/ratings.csv)，含全部 64 答的成本與判讀。48 個工作階段中，16 個有第二輪。
- `lost` 為漏失或重開有效條件，`residual` 為保留無據推論，`added` 為擅加義務，`missing` 為沒有可用交付。四欄皆為 0 才算 `pass`。`extra` 為該輪有無多問，`clean` 等於通過且無多問。1 表示該欄成立。
- 末輪通過為 A 14/24、B 18/24。事後補算的 `clean` 為共同 8、僅 A 3、僅 B 3、皆無 10，各 11/24。只有 8 對有真正續答，首答全部通過，無法估計首答錯誤後恢復的比例。

## 手動重算

從倉庫根目錄按需選用。前兩行分別讀取原版與 Claude Code 觀察。後兩行分別核對 24 對及替代判法。替代判法不增加觀察。

```powershell
python -I -B .dev/design/self-correction-2026-12-18/score.py
python -I -B .dev/design/self-correction-2026-12-18/claude.py
python -I -B .dev/design/correction-scope-2026-12-18/score.py
python -I -B .dev/design/correction-scope-2026-12-18/sensitivity.py
```
