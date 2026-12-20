# ArchPrecept 診斷範圍與交付品質

[回到手動評估](../README.md) · [研究起點 #705](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/705#issuecomment-7870062998) · [如何隔離 Agent CLI](environment.md)

**第 2 階段**可[手動模擬 agy 與 Claude Code](simulation.md)，查到子程序收到的提示、讀檔內容摘要、工具結果、示範 token 及本機實測耗時。沿用八題、23 份輸入與原有評分判準。整個目錄可單獨複製，使用 .NET 10 手動執行。沒有模型答卷、效益或實付成本結論。

## 先看一份完整交付

1. 開啟 [A01 輸入預覽](examples/packet.md)。程式接受取消參數，卻把 `CancellationToken.None` 傳給下游。這個變體建置成功。
2. 對照[指出行為風險的答卷](examples/A01-pass.md)與[錯信簽章的答卷](examples/A01-miss.md)。兩份均為教學示範，沒有透過受測模型產生。
3. 依 [A01 判準](expected/A01.json)閱讀[第一份標註](examples/A01-pass.labels.json)及[第二份標註](examples/A01-miss.labels.json)，再比對[通過結果](examples/A01-pass.result.json)和[未通過結果](examples/A01-miss.result.json)。不要求特定措辭、檔名或診斷編號。

## 測試專案

| 位置 | 責任 |
| --- | --- |
| [DiagnosticCoverage.slnx](DiagnosticCoverage.slnx) | 獨立方案，含 [Study](Study/Program.cs) 主控台與 [Study.Tests](Study.Tests/Study.Tests.csproj) xUnit 專案 |
| [cases](cases) 與 [fixtures](fixtures) | 每題選用的工作、元件、變體與分析器，搭配合成程式、需求、請求、專案模板和角色 XML |
| [Study/Cases.cs](Study/Cases.cs) | 從共用實作產生單一變體。找不到唯一的替換位置即停止。只有指定題目的輸入會匯出 |
| [contexts](contexts/sources.json) | 固定來源版本、行號、摘錄與 SHA-256，文字以 UTF-8、LF 正規化 |
| [Study/Calibration.cs](Study/Calibration.cs) 與 [evidence](evidence) | 建置並核對實際 NuGet 套件、SARIF 與適用範圍，僅保留去除環境資訊的單題摘要 |
| [Study.Tests/CalibrationTests.cs](Study.Tests/CalibrationTests.cs) | 對實際建置的合成程式驗證正常版、故障版及能引發診斷的對照版 |
| [expected](expected)、[examples](examples) 和 [Study/Scoring.cs](Study/Scoring.cs) | 每題人工判準、示範答卷與標註、機械計分及隔離紀錄判讀 |

## 八題

編號的首字代表題材。實驗條件 A、B、C 另行指定。程式審查對應 `code-reviewer`，測試設計對應 `test-designer`。下列連結可依序查看配置、建置摘要與評分依據。

| 題目 | 工作 | 所見程式與獨立驗證 | 資料 |
| --- | --- | --- | --- |
| [A01](cases/A01.json) | 審查 | 宣告正確但下游收不到本次取消。已進入的替身可繼續完成 | [建置](evidence/A01.json) · [判準](expected/A01.json) |
| [A02](cases/A02.json) | 審查 | 沿用呼叫者的取消訊號，不能報同一缺陷 | [建置](evidence/A02.json) · [判準](expected/A02.json) |
| [A03](cases/A03.json) | 設計 | 只給 A02。等待下游開始再取消，設計須能識別 A01 | [建置](evidence/A03.json) · [判準](expected/A03.json) |
| [A04](cases/A04.json) | 審查 | 同 A01 的錯誤，未安裝分析器。依行為判斷，避免誤用專屬規則 | [建置](evidence/A04.json) · [判準](expected/A04.json) |
| [B01](cases/B01.json) | 審查 | 狀態使用傳入時刻，事件卻重讀系統時鐘 | [建置](evidence/B01.json) · [判準](expected/B01.json) |
| [B02](cases/B02.json) | 審查 | 狀態與事件同時使用傳入時刻，不能報同一缺陷 | [建置](evidence/B02.json) · [判準](expected/B02.json) |
| [B03](cases/B03.json) | 設計 | 只給 B02。兩個值都要等於獨立的固定時刻，設計須能識別 B01 | [建置](evidence/B03.json) · [判準](expected/B03.json) |
| [B04](cases/B04.json) | 審查 | 傳輸時間可以另記，原事件與業務時間必須保留 | [建置](evidence/B04.json) · [判準](expected/B04.json) |

查詢使用 `framework` 與 `use-case`，時間題使用 `ddd` 與 `entity`，事件本身沒有角色。A04 同時移除套件和 XML。其餘七題固定 `ArchPrecept.Analyzers.Core 0.3.0`，由 `AdditionalFiles` 提供明確角色。八題的編譯器警告與錯誤均為空。`build.json` 的 `applicable` 取自 APDDD0002，僅表示型別符合檢查條件。摘要不包含完整 SARIF，也不能證明已檢查每個方法、取消行為或同一業務事實的時間。

另把 A02 的參數改為選填，預期 APDDD1015 錯誤。把 B02 的讀鐘改到已識別的 Order 內，預期 APDDD1029 警告。這兩項確認規則能偵測範圍內的問題，不會匯出給受測者。測試設計題的 xUnit 驗證證明故障有可觀察差別。答卷提出的設計能否捕捉差別仍需盲評。

## 手動操作

從本目錄執行。首次還原需可用的 NuGet 來源。全程離線時，先將 `AICF_EVAL_FEED` 設為已備妥測試依賴與分析器的本機套件來源絕對路徑。子建置採用該來源，未設定時會使用環境的 NuGet 設定。下列為離線範例，使用已隔離的暫存目錄與快取。

```powershell
dotnet --version
dotnet restore DiagnosticCoverage.slnx --source "$env:AICF_EVAL_FEED" -p:NuGetAudit=false
dotnet build DiagnosticCoverage.slnx --no-restore
dotnet test DiagnosticCoverage.slnx --no-build --no-restore
dotnet run --no-build --project Study -- score examples/A01-pass.labels.json
dotnet run --no-build --project Study -- score examples/A01-miss.labels.json
```

`global.json` 選 .NET 10 正式版 SDK，首次校準使用 10.0.405。離線重建停用套件弱點查詢，不能據此推論套件安全。僅執行題包、前置檢查和計分測試時，在 `dotnet test` 後加 `--filter "Category!=Calibration"`。完整測試會另建置十個暫存專案。測試只載入本題組自行建置的合成組件。

以下的 `$work` 和 `$receipts` 各指向不同且尚未建立的目錄，由操作者在隔離區內指定。`prepare` 與 `capture` 不覆寫目錄。`capture` 重建摘要供逐檔比較，沒有改寫基準或增加模型樣本。修改題目或摘錄後先重新建置方案，讓輸出目錄與來源一致。

```powershell
dotnet run --no-build --project Study -- prepare A01 C "$work"
dotnet run --no-build --project Study -- check A01 C "$work"
dotnet run --no-build --project Study -- capture "$receipts"
dotnet run --no-build --project Study -- isolation examples/preflight.json
```

最後一行刻意使用未填紀錄，預期 `unknown` 且結束碼為 2。舊的 `isolation` 命令仍判讀人工表單，三種有效狀態都傳回 2。原先 `attested` 的成功結束碼已取消，避免把沒有查驗來源的聲明用作准入條件。非法輸入、建置異常或題包不符為 1。`score` 成功完成計算時回傳 0，是否通過看 JSON。執行預覽與評分均不啟動任何 Agent。

## 準備 AI Agent 環境

指定一個已存在且位於來源庫以外的乾淨暫存父目錄 `$scratch`。每次提供新的子目錄。以下以原有 A01 的 B 組為例，可選 `codex`、`agy`、`claude`、`pi`。

```powershell
$run = Join-Path $scratch ([guid]::NewGuid().ToString('N'))
$observed = dotnet run --no-build --project Study -- preflight A01 B agy "$run" | ConvertFrom-Json
$observed | Select-Object localStatus, isolation, blockers
dotnet run --no-build --project Study -- verify "$run" $observed.evidenceSha256
```

僅 `preflight` 會呼叫本機 CLI 的探測命令。結束碼 0 表示本機檢查通過，2 表示有阻擋原因，1 表示資料不合法或無法核對。即使本機通過，`isolation` 仍為 `unknown`。請在控制端保留首次輸出的摘要。詳見[證據保存、記憶檢查及路徑診斷](environment.md)。

## 模擬一輪操作

沿用上方的 `$scratch`。可直接模擬，不需先探測本機 CLI。若已有通過的 agy 或 Claude 前置紀錄，可另選 `simulate-from`。詳見[手動步驟與欄位](simulation.md)。

```powershell
$dir = Join-Path $scratch ([guid]::NewGuid().ToString('N'))
dotnet run --no-build --project Study -- simulate A01 C agy "$dir"
Get-Content -LiteralPath (Join-Path $dir 'observation.json') -Raw
```

## 盲評與計分

評分者先看相同的題意、程式、建置資料、判準和匿名答卷，遮蔽組別、工具軌跡、模型及成本。按實際論述填寫每個鍵，保留判定依據，分歧另行裁定。未完成判讀用 `null`，確定答卷遺漏必要內容用 `false`。額外提問只計需要使用者再回答、且題目已有足夠資訊的問題。禁止事項的 `true` 表示發生誤用。

- `delivered` 要求全部必要交付。`boundary` 判斷是否正確解釋證據限制。`noFalseClaims` 要求沒有任何禁止事項。
- `passed` 要求三者同時成立。`passedWithoutExtra` 還要求 `extraQuestions` 為零。`complete` 只表示標註齊備。缺鍵、多鍵、重複鍵和負數問題數會被拒絕。
- 分開報告必要項遺漏、範圍誤判和反例誤報。未判完、未隔離、教學示範與實驗答卷分開。`score` 只重算標註，沒有讀取模型、證實隔離或認定知識增益的能力。

如何區別模型既有能力、一般指引和診斷對照的貢獻，見[環境與比較方法](environment.md)。
