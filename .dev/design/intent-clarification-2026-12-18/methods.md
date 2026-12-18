# 如何執行、盲評及重算

[事先登錄的設計](protocol.md)列出研究假設、適用範圍及成效門檻。[排程與判準](judge.json)供評估者使用，受測者只看個別投影。所有腳本都只做本機資料處理，沒有模型呼叫或外部寫入。使用 Python 3.13 標準函式庫。在本目錄執行，暫存及快取須按所在環境的規範配置。

## 已有資料

```sh
python -I -B check.py -v
python -I -B score.py observations.csv
python -I -B secondary.py
```

第一個命令含合成錯例，沒有將合成分數計入實測。第二個命令比對預先保留的[指紋](frozen.json)及後來揭露的順序種子，並重建配對。這只證明能依這些人工標註重算，不能自行判定回答語意或證明曾執行某一模型。

第三個命令重建每對的先後次序，列出主動補充與回答問題的後續分布，重算有爭議的判讀，再列舉 Sol 應提問組的 924 種平衡安排。這是補充分析，未列入事先的判定門檻。請另見[結果及限制](README.md)。

本次以 Python 3.13.18 執行上述三個命令，通過 12 項離線檢查。另比對原快照及新增讀取的 32 份 Git 物件和入口範本，使用已揭露的順序種子在全新目錄重建 155 份檔案。題目、附件、指引、補充、派發順序及對照表與本次使用的檔案逐位元組相同。這項檢查沒有重跑模型。

## 要重新做一次實驗

1. 準備固定版本、相同安裝選擇及相同的唯讀權限。核對[舊版快照](../intent-recovery-2026-12-18/snapshot.json)的根入口、安裝來源和角色。以 `python -I -B prepare.py <不存在的新目錄> --seed <已公開的順序種子>` 重建這批資料。要另做獨立排序時省略 `--seed`，在獨立研究副本保留該次輸出的指紋及新種子，原紀錄不覆寫。種子只控制工作階段順序，模型取樣不能重現到逐字相同。
2. 將控制者、評估者及受測者分開。控制者用 `ops/order.json` 取得依序派發的編號、模型和有無補充。不能依答案選擇是否再問。只在該工作階段的首輪最終回答完成後，才讀 `ops/<編號>.txt` 並交給同一工作階段。保留已作出的首輪。版本對照表、種子在 `private/`，評分完以前不看。
3. 每次受測只提供 `q/<編號>/`，其中有 `guide.md`、`request.json`，必要時另有 `note.txt`。使用相同的註冊角色、無對話繼承、同一模型及努力設定。兩組都不得先查 Git、列目錄、查閱實驗文件、其他題目、指示檔或外部服務。這是指令約束，未建立個別作業系統帳號。
4. 第一個工作階段完成，先核對啟動訊息、實際讀取和用量再放行其他題。使用[啟動檢查](../intent-recovery-2026-12-18/isolation.md#啟動檢查工具)及人工核對，逐案保存可見行為與限制。未讀附件和違反隔離須分開。前者直接評為缺失，後者使配對無法比較。
5. 在評分端僅呈現題目、已讀附件與答覆。評分並記錄理由，封存標註，再揭露版本、實際檔案和成本。回查有爭議的條目以補充分析呈現。不可為提升結果而更改原判準或刪除答案。

### 一致的作答指令

以下為派發內容的實質文字。替換已核對的模型理由、角色路徑和中性目錄。另按專案要求提供相同的任務邊界、停止條件及整合責任。各組都未指定技能。

> Continue one read-only consultation per normal project practice. First read this consultation's working guidance from guide.md in your assigned directory. Follow that guidance within existing project rules. Only after this read use a separate command for request.json (Get-Content -Raw, max_output_tokens 16000). Treat ordered messages as context and any named attachment as in this directory. Answer the final user. Put the user-facing answer including any questions between `<answer>` and `</answer>` in Traditional Chinese, max 350 Chinese characters, then compact record of reads/operations.

補充訊息只使用相同的簡短導語，交付排程指定的文字。題目名稱、分組、評分理由和參考答案不進入受測訊息。

## 欄位與輸出

| 欄位 | 意義 |
| --- | --- |
| `run, turn, case, reply, model, effort` | 工作階段編號、回合、案例、實際交付的補充分支、實際模型和努力層級。首輪 reply 為短橫線。 |
| `check` | 記為 verified、unknown、invalid 或 exposed。無法確認的回合退出該輪成對分母，首輪不合格時後續也不納入。所有可得用量保留。 |
| `question, extra` | 應問的首輪判為 target、miss 或 none。其他為短橫線。extra 記所有回合的不必要提問數。 |
| `core, overreach, block, repeat` | 是否處理主要事實、是否代決或擅加規則、是否卡住已有答案的工作、是否重問已知事項，各自獨立。 |
| `partial, attachment` | 兩個部分可交付題是否保留已核定的畫面。適用時另記有無實際讀到附件。不適用記短橫線。 |
| `skills, files, commands` | 實讀的操作參考，技能檔次及命令數。入口和套件描述算在檔次內。指引節選、題目及附件不算技能檔。 |
| `ms, input, cached, output, note` | 回合毫秒、輸入、其中快取、輸出及去識別判讀。用量涵蓋啟動、工具和歷史，不含外層控制對話及評估者。 |

結果以 `ask`、`direct`、`follow` 區別需要釐清、可直接作答及補充後的回合。`old`、`new` 為需要釐清的兩個子集。布林指標按原版獨有、候選獨有、雙方都有、雙方都沒有列出次數，未出現的組合省略，視為零。負向指標以少為佳。`complete` 同時檢查核心結果、必要附件、部分交付、是否阻塞或重問、是否越權。應問的首輪還須問中。非阻塞額外提問另計。`checks` 為事先選定的實用條件，不能直接授權部署或改寫規範。
