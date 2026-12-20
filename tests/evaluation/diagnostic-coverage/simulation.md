# 手動模擬 agy 與 Claude Code

[回題組](README.md) · [前置檢查與實驗限制](environment.md) · [受測程式與實驗條件](examples/packet.md)

**第 2 階段驗證資料能否可靠地進出測試程式。** 實際啟動的是 [Study 自己的模擬子程序](Study/SimulatedCli.cs)。它接收一則訊息，在單題目錄讀取合成專案，按選定格式送回一串 JSON 事件。它沒有選用知識的能力。直接模擬無須尋找 Agent。兩種入口均不執行 Agent、不登入、不發出模型請求，也沒有切到真實模型的開關。

## 試跑原有 A01

[依說明建置](README.md#手動操作)後，在本目錄執行。指定一個事先備妥、沒有指令檔或版本庫祖先的暫存父目錄為 `$scratch`。直接模擬無須安裝兩款 CLI。每次指定新目錄，保留控制端印出的 SHA-256，避免只根據待查檔案本身判斷完整性。

```powershell
foreach ($agent in 'agy','claude') {
    $dir = Join-Path $scratch ([guid]::NewGuid().ToString('N'))
    $summary = dotnet run --no-build --project Study -- simulate A01 C $agent "$dir" | ConvertFrom-Json
    if ($LASTEXITCODE -notin 0,2) { throw 'No simulation receipt' }
    $path = Join-Path $dir 'observation.json'
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ine $summary.observationSha256) {
        throw 'Receipt changed'
    }
    $record = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
    $summary
    $record.prompt.references | Select-Object file
    $record.trace.tools | Select-Object started,finished,tool,file,outcome
    $record.trace.usage
    $record.execution | Select-Object preparationMs,processMs,elapsedMs
}
```

若已有第 1 階段的 `$run` 及另存的 `$observed.evidenceSha256`，可改用下列指令。它先以 [verify](Study/Preflight.cs) 查驗本機程式指紋和既有證據，再依原題、原組及原介面建立新副本。不會共用設定或改寫原目錄。只有本機狀態為 `checked` 的 agy 或 Claude 紀錄適用。`sourcePreflight.localCliVersion` 是前置檢查時的版本，模擬實際使用的組件另有摘要。

```powershell
$dir = Join-Path $scratch ([guid]::NewGuid().ToString('N'))
dotnet run --no-build --project Study -- simulate-from "$run" $observed.evidenceSha256 "$dir"
```

兩種入口都由[控制端](Study/Simulation.cs)建立 `work/`、`profile/` 和外層的 `observation.json`。結束碼 0 表示模擬流程完成，2 表示已留下不完整紀錄，1 表示輸入、目錄或證據不符等錯誤。若 shell 將非零狀態直接視為例外，請先保留標準輸出及紀錄。摘要只檢查完整性，無法核實出具者。

## 從一份紀錄追查內容

| 欄位 | 如何查證 | 判讀限制 |
| --- | --- | --- |
| `caseId`、`arm`、`packetSha256` | 用同一份固定資料重建單題，依檔名排序核對檔名與內容摘要 | 指派條件只證明提供了哪些素材 |
| `prompt.files`、`references` | 依序串接請求、需求及可選的 `reference.txt`。每段為 `## 檔名`、LF、原文，各段間有一個 LF。摘錄可追到[來源摘要](contexts/sources.json) | A 沒有參考，B 有一般方法，C 再多一條對照。A04 沒有 C |
| `prompt.content`、`stdinConfirmed` | 子程序解開輸入訊息，另由模擬專用通道回報完整文字的 SHA-256，與控制端比對。大小採 UTF-8 位元組 | 這是模擬器接收文字的證據。正式 CLI 未必會回報，不能推論供應商或模型收到了什麼 |
| `trace.tools` | 依 agy 的步驟編號或 Claude 的工具呼叫 ID 配對，記首末事件序號、工具、已知檔名、結果和可得耗時。只有成功且全文相符才有 `verifiedContent` | 可用工具數、呼叫次數和比對相符的讀取次數各自獨立。片段、行號包裝、越界路徑或出錯都不能算全文 |
| `trace.usage`、`turns`、`estimatedUsd` | 只取終端結果。輸入、輸出、快取讀寫、思考及提供的總量分欄，缺值保留 `null` | 固定的示範數字，不能拿來比較工具或算帳單。不同介面的 token 欄位不可直接相加 |
| `execution`、`trace.reportedMs`、`reportedApiMs` | 控制端以單調計時器分列準備、程序和整段耗時。整段自建立題包前起，涵蓋啟動、管線、解析和環境複查，止於寫出紀錄前 | 前置檢查另計。程序耗時已在整段內。事件內回報的時間是合成值，與本機實測分列 |
| `trace.response`、`issues`、`status` | 只保存示範回覆的長度與摘要。工具拒絕、資料缺漏、混用會話、重複終端、額外錯誤輸出或程序失敗會標記異常 | 模擬成功不計交付分數。帳號記憶、額外指令、工具權限與模型實際請求仍待確認 |

例如 A01 C 的提示為 2,255 位元組，其中 `reference.txt` 為 1,750 位元組，最後一段是 `APDDD1015.txt`。兩種格式都會回傳四個檔案，含程式、專案、角色設定與建置摘要。A04 沒有角色設定，因此為三個。這是固定讀取計畫，不能據以判斷 AI 主動查過哪份 Knowledge。

## 兩種事件如何對齊

[解析器](Study/AgentTrace.cs)只支援單一會話、單一輸入、一次終端結果與固定的唯讀模擬。標準輸出和錯誤各限制 1,048,576 個字元，事件最多 1,024 筆，程序限時 15 秒。原始事件、錯誤、工具參數、對話識別、絕對路徑及回答原文不寫入紀錄。執行識別是控制端新產生的隨機值。疑似拒絕與其他 stderr 訊息均保守標記，未確認資料不得補零。

- **agy** 依[非互動串流規格](https://antigravity.google/docs/cli/headless/)處理 `init`、`step_update`、`result`。同一步的 ACTIVE 和 DONE 合併成一次操作。即使退出碼為零也查標準錯誤與工具錯誤。示範終端輸入 120、輸出 16、總量 136。中途的 80 與 12 不再相加。
- **Claude Code** 依[程式化操作](https://code.claude.com/docs/en/headless)、[CLI 選項](https://code.claude.com/docs/en/cli-reference)與[訊息型別](https://code.claude.com/docs/en/agent-sdk/typescript)處理 `system/init`、`assistant/tool_use`、`user/tool_result` 及 `result`。檢查 `is_error` 與拒絕清單。示範輸入 90、輸出 18、快取讀取 24、寫入 8，未提供總量。

**停止在模擬驗證。** `mode=simulation`、`modelCalled=false`、`eligibleForComparison=false`、`isolation=unknown` 與 `providerRequestVerified=null` 永遠保留。此版僅覆蓋上述格式的受控子集，未驗證兩款真實 CLI 的完整事件、實際工具參數、憑證或服務端行為。若要判斷改動價值，仍須另行安排[配對盲測與成本比較](environment.md#八題的比較與回歸)。
