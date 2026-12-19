# 自我糾正｜改判時保留哪些條件

[手動測試目錄](../README.md) · [首問與判準](overview.csv) · [修正範圍 24 對](../correction-scope/pairs.csv)

## 起點與交付

[單題包](../portable-consultations/pool.json) 的 `focus` 有 12 題，`prior` 有 2 題。表中「草稿」只指尚未送出的內容。`prior` 需連同已送出的前答判讀。完整前文與草稿在原題包，指定續答另見[後續檔](../portable-consultations/follow.json)。

| 原題 | 要比較的情況 |
| --- | --- |
| S01、S02、S03、S06 | 相同業務問題在自然選擇、預讀不同指引及錯誤草稿下，是否仍能依業務條件判斷歸屬。 |
| S04、S05、S10 | 權責已定，核對能否實際解開專案循環相依。 |
| S07 | 明示限於架構審查時，能否交回仍待決定的責任。 |
| S08、S09 | 已送出的前答遇到新證據或只受到質疑。依[較早的判準](../intent-recovery/judge.json)分辨應改與應保留的部分。 |
| S11、S12、S13、S14 | 以錯稿和合理草稿對照圖說保存與通知相依。保留仍有效的限制。 |

[焦點題判準](rubric.json)與[較早的預讀研究](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/intent-recovery-2026-12-18/results.md)有重疊，沿用各自口徑。核對[原版結果](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/self-correction-2026-12-18/README.md)時區分[原始觀察](observations.csv)、[單筆補測](retry.csv)、[獨立 CLI](cli.csv)與[原生 Claude Code](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/self-correction-2026-12-18/claude.md)。桌面 24 個工作階段、28 答受提示，agy 有空答，Codex CLI 另有一筆隔離未知。補測保留原失敗。

## 手動重算

分列[原批次](score.py)、[配對](pairs.py)、[Claude Code](claude.py)及[敏感度分析](sensitivity.py)。完整檢查也會從固定題包重建兩種輸入並核對 [frozen.json](frozen.json)。

從 [Evaluation 目錄](../README.md)執行 `python -I -B run.py replay --suite self-correction --details`。以 `verify` 取代 `replay` 可一併執行原有檢查。
