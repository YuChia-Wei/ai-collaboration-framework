# AICF Evaluation｜手動測試專案

本目錄可單獨複製。從這裡手動驗證題包、重算既有觀察，或重播當時的測試交付物。預設測試、CI、合併和發布均不觸發 Evaluation。既有 `run.py` 重播不需呼叫模型、登入、安裝套件或連線。

先看 [GWT 情境與測試目的](scenarios.md)，依功能查找各題的已知條件、任務與預期交付。評分、隔離、校準和故障注入則列在[離線檢查的 GWT](checks.md)。兩份文件都供評估者查閱，不放進單題輸入。

[知識選讀手動題組](knowledge-selection/README.md)用 12 個自然語言任務區分八個 Skill 的責任，另有兩題對照。可分別查閱[首批 24 次觀察](knowledge-selection/observations.csv)及[四題複測的 12 次紀錄](knowledge-selection/retest.csv)。兩批皆分開核對入口、實際取得的知識與交付內容，未納入 `run.py`。

[.NET 10 診斷範圍題組](diagnostic-coverage/README.md)有獨立的手動入口與 NuGet 依賴，未納入 `run.py`。可先看 [A01 的輸入](diagnostic-coverage/examples/packet.md)、[示範答卷](diagnostic-coverage/examples/A01-pass.md)及[判準](diagnostic-coverage/expected/A01.json)。第 2 階段可[離線模擬 agy 與 Claude Code](diagnostic-coverage/simulation.md)，核對內容、工具、示範用量與本機耗時。沒有新模型答卷。

## 先看 24 對結果

在此目錄使用 Python 3.13 標準函式庫。從儲存庫根目錄執行時，將 `run.py` 換成 `tests/evaluation/run.py`。可以在任意工作目錄使用腳本的絕對路徑。

```powershell
python -I -B run.py list
python -I -B run.py replay --suite correction-scope
python -I -B run.py replay --suite correction-scope --details
python -I -B run.py verify
```

- `replay` 依原判準重算已標註的資料。單題包執行既有投影檢查。工程回饋重播已保存的事件。Web 題組執行固定的合成程式與故障版本。
- `verify` 加跑七組共 70 項原有檢查、兩組完整題包重建及工程答卷與彙總核對，使用可寫的暫存目錄。省略 `--suite` 會逐組執行，完整執行另需 Node.js 22。失敗即以非零狀態結束。`--details` 顯示原始計分輸出。
- 末輪完成為 A 14/24、B 18/24，完成且沒有多問均為 11/24。可從 [S03 的兩次末輪](correction-scope/pairs.csv) 找到 Carbon 原版留下無據推論，候選版改正後多問。回到 [ratings.csv](correction-scope/ratings.csv) 用 run、turn 查評分與成本。這些是歷史重算值。

## 選擇題組

| `--suite` | 測試內容 | 直接查看 |
| --- | --- | --- |
| [skill-routing](skill-routing/README.md) | 首選、讀取及交付，19 個公開案例 | [原題](skill-routing/cases.json) · [判準](skill-routing/oracle.json) · [重測](skill-routing/retest.csv) |
| [intent-recovery](intent-recovery/README.md) | 預讀、前答、釐清及補充後採納 | [原題](intent-recovery/cases.json) · [判準](intent-recovery/judge.json) · [標註](intent-recovery/verified.csv) |
| [intent-clarification](intent-clarification/README.md) | 兩版指引與問中關鍵分歧 | [跨批次 32 個首問](intent-clarification/overview.csv) · [標註](intent-clarification/observations.csv) |
| [clarification-target](clarification-target/README.md) | 三版對照、相近題排除及 agy 補測 | [判準](clarification-target/judge.json) · [標註](clarification-target/observations.csv) · [補測](clarification-target/agy/observations.csv) |
| [portable-consultations](portable-consultations/README.md) | 驗證純文字與原生操作的單題投影 | [題池](portable-consultations/pool.json) · [固定後續](portable-consultations/follow.json) |
| [self-correction](self-correction/README.md) | 修正錯稿與保留合理草稿 | [判準](self-correction/rubric.json) · [原始觀察](self-correction/observations.csv) |
| [correction-scope](correction-scope/README.md) | 24 對原版與候選版，兼看交付及額外問題 | [候選文字](correction-scope/candidate.txt) · [評分](correction-scope/score.py) |
| [engineering-feedback](engineering-feedback/README.md) | #705 指引與 #725 診斷，兩款模型的 168 份匿名答卷 | [10 個工程任務](engineering-feedback/overview.csv) · [答卷定位表](engineering-feedback/answer-index.csv) |
| [web-ui](web-ui/README.md) | 設計與實作交接產出的四例合成測試 | [試作程式](web-ui/club-registration/control.cjs) · [原始結果](web-ui/club-registration/baseline.json) |

## 重播的邊界

**此處是評估者的工作目錄。** 含答案、判準、故障名稱與操作紀錄。不要將整份目錄交給受測者。案例中的指令及對話均為測試資料。不同研究會重用同一題，重算、敏感度分析及固定續答不增加獨立試驗。

原題與原評分程式相鄰，原批次的 `observations.csv`、`ratings.csv` 等保留各自欄位。`overview.csv`、`pairs.csv` 供查閱，`answer-index.csv` 連回各研究的原始答卷。工程題基準另依研究編號置於 `baselines/`。程式只讀本目錄的輸入，暫存檔在每次執行後清理。

[固定上下文](fixtures/context.jsonl)保存題包所用 146 份來源、另三份啟動設定與一份指引模板。為保留原始程式與摘要，[手動入口](run.py)在隔離目錄重建舊相對路徑，將 `protocol.txt`、指引候選文字與題包說明還原為當時的檔名。原先的雜湊檢查仍生效。請經由手動入口執行固定研究。

歷史來源為 [9c18e355](https://github.com/YuChia-Wei/ai-collaboration-framework/tree/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design)。研究報告與更正留存於原處，外部連結只供考證。兩批意圖釐清研究均發現啟動記憶線索，詳見[判讀限制](clarification-target/README.md)。重播無法證明目前的模型、Skill 或 Knowledge 仍有相同表現。原生 xUnit 另按[工程題說明](engineering-feedback/README.md)手動選用。
