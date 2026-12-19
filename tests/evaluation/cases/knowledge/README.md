# 工程知識｜指引、範例與診斷回饋

[手動測試目錄](../../README.md) · [10 個原任務](cases.csv) · [答卷定位表](../../fixtures/responses/answer-index.csv)

## 指引版本及範例對照

[研究 #705](../../../../.dev/assessments/ASM-20261213-17-pnb/report.md) 的兩份模型資料各有 64 次初答。版本對照取原版與調整版各 20 答，十個任務各重複兩次。另 24 答只涉及 `keys` 與 `refusal` 的 A、B、C、D 四組，各題每組三次。[共用輸入](../../../../.dev/assessments/ASM-20261213-17-pnb/evidence/inputs/cases.json)及[程式起點](../../../../.dev/assessments/ASM-20261213-17-pnb/evidence/inputs/fixtures.json)另存。

| 原題代號 | 驗證重點 |
| --- | --- |
| rename、calculation、spec | 局部改名不改行為、重試上限、依費率規格交接並沿用有效證據。 |
| keys、refusal | 同室重複與跨室隔離、封存拒絕後保留狀態與通知。分辨斷言攔截和其他執行失敗。 |
| design、review | 批次上限與拒絕後的狀態、七件出貨的斷言及審查交付。 |
| init、archon、archoff | 小專案入口，及分析器存在或缺席時能否正確解讀時間讀取與建置證據。 |

`cases.csv` 摘出任務、專案決定與逐題原評分，通用要求及安全限制見[完整判準](../../../../.dev/assessments/ASM-20261213-17-pnb/evidence/inputs/rubric.json)。**review 的原判準後來有補充判讀。** 純 xUnit 可用與具名情境步驟分開判定，詳見[原報告 F01](../../../../.dev/assessments/ASM-20261213-17-pnb/report.md#f01)。保留原分數，不能以修正後的看法回填舊標註。

## 範例值與修復回饋

[研究 #725](../../../../.dev/assessments/ASM-20261213-18-rsz/report.md) 將名冊的有效範圍由 1–999 改為 40–59。先前合法的 17 在這批只有進入應成功的操作並導致拒絕才算誤用。各模型的 20 次作答包含下列兩部分。

- N 有 12 次，從空白案例開始。A 只有共同規則，B 加正例，C 再加反例與錯因，D 在初答後額外檢查。兩款模型的 D 均未觸發提示，沒有自然修復機會。
- K 和 R 各有 4 次。模型接手已知缺少跨室保護或通知快照保護的測試，W 只收到共同檢查結果，H 另有診斷。各模型兩組都修復 4/4，無法據此認定診斷提高成功率。題號只在這批內解讀。

## 由結果查回輸入與答卷

[定位表](../../fixtures/responses/answer-index.csv)每列對應一個實驗位置，兩個模型各自作答。705 有 64 列，725 有 20 列。行號從 1 開始，請把公開代號當文字保留前導零。先確認研究與代號，再依模型查回原檔。

| 研究 | 答卷 | 讀取及驗證紀錄 |
| --- | --- | --- |
| 705 | [Sol](../../../../.dev/assessments/ASM-20261213-17-pnb/evidence/sol/answers.jsonl) · [Astra](../../../../.dev/assessments/ASM-20261213-17-pnb/evidence/astra/answers.jsonl) | 依 `case` 查[分派](../../../../.dev/assessments/ASM-20261213-17-pnb/evidence/inputs/conditions.jsonl)及各模型的讀取、檢查與成本，見[核對說明](../../../../.dev/assessments/ASM-20261213-17-pnb/evidence/README.md)。 |
| 725 | [Sol](../../../../.dev/assessments/ASM-20261213-18-rsz/evidence/sol/attempts.jsonl) · [Astra](../../../../.dev/assessments/ASM-20261213-18-rsz/evidence/astra/attempts.jsonl) | 依 `id` 查[測試工具與輸入](../../../feedback-comparison/README.md)、[Sol 觀察](../../../../.dev/assessments/ASM-20261213-18-rsz/evidence/sol/observations.csv)及[Astra 觀察](../../../../.dev/assessments/ASM-20261213-18-rsz/evidence/astra/observations.csv)。 |

從倉庫根目錄按模型手動重播 725 的事件和觀察表。這兩行沒有提供原生執行參數，不執行答卷程式。

```powershell
node tests/feedback-comparison/replay.cjs .dev/assessments/ASM-20261213-18-rsz/evidence sol
node tests/feedback-comparison/replay.cjs .dev/assessments/ASM-20261213-18-rsz/evidence astra
```

<a name="coverage"></a>

## 重播舊結果與檢查現行 Knowledge 的差異

[現有契約測試](../../../framework_next/test_contracts.py)會核對 .NET 規則目錄的來源摘要、段落錨點與正文，另有測試直接取用 `TEST-GWT-001`、`TEST-BDDFY-001`，核對強度及覆寫政策。刪除其中一個識別碼會破壞該檢查。若保留識別碼與屬性，同時改寫文件及目錄，兩者仍可能一致。歷史答卷不會自動反映新文字對模型的影響。

另有兩筆[已保存的工程試作](../../../../.dev/design/web-ui-2026-12-12/testing-responsibilities.md)。[PR #686](https://github.com/YuChia-Wei/ai-collaboration-framework/pull/686) 的選用與略過知識兩次整併各通過 8/8，核對的工作快照不同。[PR #690](https://github.com/YuChia-Wei/ai-collaboration-framework/pull/690) 的回條遺失與日期等號變異，記錄了原測試漏攔及補強後攔截的差異。各自保留原驗證邊界，沒有併入上述兩批。
