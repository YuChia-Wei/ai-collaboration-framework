# Agent 執行環境與比較方法

[題組與手動入口](README.md) · [歷史啟動記憶更正](../clarification-target/isolation-update.md) · [空白隔離紀錄](examples/preflight.json)

第 1 階段準備環境並收集本機證據。第 2 階段[離線模擬兩款 CLI](simulation.md)，以另一個 .NET 程序核對收到的文字及工具讀取。正式模型試驗仍需另外安排。主控台不建立虛擬機、不操作帳號、不安裝 AICF，也不宣稱能檢查遠端隱藏狀態。

## 第 1 階段的手動前置檢查

在[測試方案](DiagnosticCoverage.slnx)建置後，為每題、每個條件及每個 CLI 選一個不存在的中性子目錄。父目錄須已存在、可寫、沒有目錄連結，並在來源庫和私人專案以外。先確認 PATH 中的程式可信。工具僅接受 `codex`、`agy`、`claude` 和 `pi`，透過 PATH 的絕對目錄直接尋找原生命令。Windows 僅探測 `.exe`，不經 shell 執行別名或命令包裝檔。

以下在本題組目錄執行。將 `$scratch` 設成已核准的暫存父目錄，`$controller` 設成受測者無法讀取的控制端目錄。兩者都需事先備妥。可切換 `$agent` 或指定既有題號與條件。每次重新執行都產生新目錄。

```powershell
$agent = 'codex'
$run = Join-Path $scratch ([guid]::NewGuid().ToString('N'))
$record = Join-Path $controller ("{0}.json" -f (Split-Path -Leaf $run))
$lines = dotnet run --no-build --project Study -- preflight A01 B $agent "$run"
if ($LASTEXITCODE -notin 0,2) { throw 'No valid preflight receipt' }
$lines | Set-Content -LiteralPath $record -Encoding utf8
$observed = Get-Content -LiteralPath $record -Raw | ConvertFrom-Json
$observed | Select-Object localStatus, isolation, blockers
dotnet run --no-build --project Study -- verify "$run" $observed.evidenceSha256
```

`preflight` 會自行準備題包，無須先執行 `prepare`。在會將非零結束碼視為例外的 shell 中，另處理結束碼 2 以保留阻擋紀錄。`verify` 只核對既有證據，不再啟動外部 CLI。保存第一次的 `evidenceSha256`，不要事後從待驗檔案重新計算來取代它。摘要可偵測資料被換掉，不能驗證出具者身分。

| 產物 | 內容 |
| --- | --- |
| `work/` | 原有單題輸入。若未來讓 Agent 存取專案，只掛入這一層 |
| `profile/` | 乾淨的家目錄、CLI 設定、快取、暫存與工作階段位置。`controls` 的位置相對於此目錄 |
| `evidence.json` | 版本、執行識別、時間、位置綁定摘要、題包與設定摘要、上層線索、命令支援、探測結果和可取得的記憶證據 |
| 標準輸出 | 控制端保存的摘要、`localStatus`、`blockers`、`isolation` 與未知範圍 |

[環境準備](Study/LocalEnvironment.cs)會查目錄本身與上層常見的指令、設定、版本庫及技能入口。發現線索時停止啟動 CLI，留下 `ancestor-context`。它採保守聯集，無法列舉所有自訂探索位置。受測目錄不應包含 `evidence.json`、控制端紀錄或其他試題。目錄分離本身無法限制程序讀取父目錄。

[能力檢查](Study/CliProbe.cs)在一次性副本執行版本與說明，子程序只繼承有限的作業系統設定，分開家目錄、設定和快取。Codex 另核對記憶功能狀態，條件允許時使用無題目文字的 `debug prompt-input` 預覽。只留下訊息數、提示摘要與線索判讀。這些命令不送出題目，不主動登入或要求推論。CLI 本身仍可能使用受管設定或作業系統服務。一次性副本用完即刪，正式的 `profile/` 不會用來跑探測。

[證據回讀](Study/Preflight.cs)會檢查目錄位置、檔案內容、外部保存的摘要、上層線索、可用的執行檔雜湊及 Windows 路徑結果。換版本、移動目錄、修改材料或產生新記憶後，重新建立前置檢查。舊紀錄只對當時的環境有效。

| 結束碼 | 解讀 |
| --- | --- |
| 0 | 本機前置檢查通過。實際送出請求、服務端記憶、受管來源、工作階段及工具存取仍待驗 |
| 2 | 已取得阻擋紀錄。檢查 `blockers`，不要當作模型失敗。`verify` 讀回相同的阻擋紀錄也傳回 2 |
| 1 | 無法產生或信任紀錄，例如覆寫、外部摘要不符、環境漂移、未知題號或輸入不合法 |

### Windows 上的 Codex 設定目錄

[路徑診斷](Study/CodexHomeCheck.cs)在同一目錄取得控制代碼，分別查詢 DOS 及 NT 路徑，只保存 Win32 回傳碼。`openError=0`、`dosError=1`、`ntError=0` 表示能開啟目錄、能查到 NT 名稱，但 DOS 路徑查詢不受支援。對照 [Codex 0.179.0 的設定目錄處理](https://github.com/openai/codex/blob/rust-v0.179.0/codex-rs/utils/home-dir/src/lib.rs)、[Windows API](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getfinalpathnamebyhandlew) 與 [OSFMount 已知限制](https://forums.passmark.com/osforensics-osfmount-osfclone/49217-win32-api-function-getfinalpathnamebyhandlew-fails-on-volume-mounted-by-osfmount)。`codex-home-dos-path-unavailable` 代表本機前置條件未滿足，`codex-home-canonicalization` 代表 CLI 也回報解析失敗。程式不會重掛磁碟、另選位置、移除 `CODEX_HOME` 或借用個人設定。

## 哪一種工作目錄

| 目的 | 初始化 | 可以解釋的結果 |
| --- | --- | --- |
| 純提示或無程式題 | 從乾淨映像建立空目錄，只提供這次允許的需求與材料 | 給定文字和工具條件下的表現 |
| 本題組的程式審查或測試設計 | 評估端用 `prepare` 產生一份最小專案，只掛載該份輸入。請求與需求都要交付。可唯讀查看，建置由評估端預先完成 | 指定參考文字對交付的影響 |
| 未來測原生 Skill、發現和按需查詢 | 另建中性下游範本。在固定版 AICF 上鎖定安裝選項、產物與知識摘要，再複製成每次的工作目錄。只在候選組變更待測設定 | 原生工具、安裝、選用與取用的整體表現 |
| 未來需要實作或建置 | 從相同的合成快照提供可寫副本與獨立輸出層。鎖定 SDK、套件、建置選項與允許的命令，從可信套件來源離線還原。隱藏對照和測試在評估端另跑 | 修改後的程式是否達成交付 |

要評估某版安裝，事前解析一次確切版本並固定檔案摘要。更新時建立另一批，避免每次安裝浮動的最新版。若需要 Git，重新建立只有該版必要內容的中性歷史。保留相同的基底提交和待審差異。不得掛入來源庫的 worktree、共用物件庫、已刪答案、其他分支或遠端。只需要部分程式時，保留能重現行為、角色與版本的最小相依集合，用可控制替身取代外部系統。避免複製真實下游專案與私人資料。

## 這次可準備的條件

- **A** 只有專案、需求、請求和建置摘要。可測量這套工具與提示下的基準，無法分離模型訓練時學過什麼。
- **B** 在 A 上加入固定的任務方法與相關的一般規範。有套件時也加入適用範圍說明。一般規範已涵蓋必要取消參數、同一事實應共用時刻與獨立技術時間。這是受控摘錄，完整安裝的效果需另測。
- **C** 在 B 後附加該題的單條 `diagnostic-mapping.yaml` 摘錄。未安裝套件的 A04 只產生 A、B。合計 8 + 8 + 7 = 23 份可產生的輸入，沒有模型觀察。A04 仍能查出答卷誤用，是否會主動載入不適用資源留給原生選用試驗。

[摘錄清單](contexts/sources.json)固定於來源提交。B、C 的 `reference.txt` 是待提供的內容。模擬控制端先送入完整文字並核對收件摘要與順序。正式試驗仍須另驗 CLI 實際送往模型的內容。題目文字和程式、工具權限、時間上限一致。檔案存在只證明可取得。送入、主動選用、可見的正確應用與交付改善分別記錄。這項研究沒有替任何 Skill 新增合法讀取權。

## 每次啟動前後

歷史兩批分別有 54/54、81/81 個工作階段在啟動摘要出現相關線索，即使原題投影通過檢查仍受影響。另一批 0/47 只表示沒有命中那組線索。驗證需涵蓋啟動資料、可讀範圍與交付期間的事件。

1. **拆開控制端與受測端。** 控制端保管案例編號、條件、判準、故障、映像摘要、答案及工具紀錄。為每個題目、條件、重複次數建立一次性使用者環境，從同一乾淨映像重設，使用中性名稱及工作路徑。只掛入該次必要檔案。不能從工作目錄向上讀到評估專案、父層指令、私人設定或相鄰題目。
2. **檢查帳號和本機兩層。** 使用獲准的專用測試身分，確認服務端歷史引用、個人化、記憶讀寫與組織注入的實際狀態。每次分離使用者家目錄、CLI 設定、過往工作階段、快取、索引、專案記憶和暫存。禁用未列入的外掛、連接器、搜尋、共享技能、背景服務和續接功能。僅向執行端提供必要的短效驗證管道與模型端點。重設本機目錄無法清除伺服器端記憶。
3. **核對輸入。** 在控制端執行 `check`，比對目錄內的檔名、位元組與檔案類型，拒絕多檔、子目錄和符號連結。另核對父目錄、掛載、硬連結、權限、環境變數、套件文件與網路可達範圍。`check` 只驗一般檔案集合，無法建立作業系統隔離。不可把含答案的 Study 程式及其 data 目錄交給受測者。
4. **核對啟動和實際存取。** 使用全新會話。逐項比對首個工具操作前的有效指令、記憶摘要、可見能力、工作區來源與原始輸入。另檢查交付之前的讀取事件、回傳內容和額外注入。事前列出不得出現的舊案例、答案與更正線索，必要時用無關的合成標記檢查跨目錄滲漏。沒有命中標記不足以證明無記憶。工具看不到必要的啟動層時，保留未知。
5. **保留可核對的紀錄。** 使用[隔離紀錄](examples/preflight.json)的副本。六項分別對應全新設定、帳號隔離、專案隔離、新會話、啟動檢查與存取限制。`true` 需有獨立依據，`false` 表示已知未滿足，`null` 表示無從確認。`evidenceRef` 只填去識別的內部紀錄代碼，不能填原文、憑證或本機路徑。開始前能確認的先填，其餘待啟動與結束後核實。未確認的帳號或存取控制不可用於乾淨盲測。
6. **判斷可否納入。** 有任一否定即 `excluded`，缺依據或存在未知即 `unknown`。全項肯定且有紀錄代碼僅表示操作者已作證，`attested` 不會遠端驗證真實性。評估端另核對檔案、實際交付、版本與證據。已知污染時停止受影響批次、隔離原紀錄、追查共用映像和帳號。需要補測時從修復後的環境重跑受影響的整組配對，保留原批次及排除原因，不挑選失敗答卷重跑。不可用未驗證批次支持無記憶結論。

受測者只交付審查或測試設計。評分者先盲評，再將結果與觀察資料關聯。原始紀錄只在允許的受限位置保存，提交內容只保留必要的去識別資料與可公開的合成範例。不得要求模型提供隱藏推理。

## 四種 CLI 可以留下什麼證據

以下是手動試驗的操作參考，依 2026-12-20 可取得的官方文件整理。各版本可能不同。先核對實際執行檔、版本和說明，再確認有效設定。`preflight` 只執行本機探測，不會向這些 CLI 提交題目。CLI 支援某個選項、這次確實套用、送出的內容符合預期，分別要有證據。

第一輪若只想比較 A、B、C 提供的文字，可在控制端把同一題的檔案依固定檔名順序與格式組成單次輸入。把 `request.md` 作為任務，其餘檔案標明為材料，條件允許的 `reference.txt` 放在固定位置。送出前核對每段的內容摘要。優先關閉工具或使用受限的唯讀工具。沒有工具的比較與可以自主讀取檔案的比較分組報告。兩者都不能代替日後的原生安裝與選用測試。

### Codex CLI

- [本機記憶](https://learn.chatgpt.com/docs/customization/memories)與 ChatGPT 網頁記憶分開。每次用獨立的 `CODEX_HOME` 及作業系統使用者環境。確認 `features.memories`、`memories.use_memories` 和 `memories.generate_memories` 的有效設定已關閉。若使用 `--ignore-user-config`，不能再依賴被忽略的使用者設定檔。
- 檢查[各層指令](https://learn.chatgpt.com/docs/agent-configuration/agents-md)、[技能來源](https://learn.chatgpt.com/docs/build-skills)和[專案與受管設定](https://learn.chatgpt.com/docs/config-file/config-basic)。`--ignore-rules` 只涉及執行政策檔，`--ephemeral` 只控制工作階段檔案保存。
- 可先用 [`codex debug prompt-input`](https://learn.chatgpt.com/docs/developer-commands?surface=cli) 檢查啟動輸入，比對目錄、身分、設定和正式執行參數。預覽與正式執行若有差異，保留缺口。另從 [`exec --json`](https://learn.chatgpt.com/docs/non-interactive-mode) 核對工具和用量。預覽不能證明後續每次請求或服務端的狀態。無法解析隔離目錄時，停止該路徑的檢查，避免退回私人設定。

### Claude Code

- [自動記憶](https://code.claude.com/docs/en/memory)預設由同一儲存庫的 worktree 共用。每次建立獨立的 `CLAUDE_CONFIG_DIR` 和中性專案，另查自訂記憶位置。可用 [`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` 及 `CLAUDE_CODE_DISABLE_CLAUDE_MDS=1`](https://code.claude.com/docs/en/env-vars) 控制自動記憶和指令檔載入。也要核對 `AGENTS.md`、規則、匯入及組織設定。
- [`--bare`](https://code.claude.com/docs/en/headless) 略過多項自動探索，仍會讀取設定。使用 Anthropic 服務時需可用的 API 驗證方式，不能沿用一般訂閱登入。若需保留原驗證方式，可另評估 [`--safe-mode`](https://code.claude.com/docs/en/debug-your-config)，仍可能有受管政策及掛鉤。不可為測試自行切換帳號或計費途徑。
- [`--no-session-persistence`](https://code.claude.com/docs/en/cli-reference) 控制列印模式的工作階段保存。一般模式可用 [`InstructionsLoaded`](https://code.claude.com/docs/en/hooks) 觀察啟動及延遲載入的指令檔，無法阻止載入或列舉所有記憶。停用掛鉤的模式沒有事件也不能當作乾淨證據。

### Antigravity CLI（agy）

- 使用新會話與獨立使用者設定，避免續接、共用伺服器與遠端專案。版本支援時用 [`--no-server`](https://antigravity.google/blog/agent-view-in-antigravity-cli/) 分開伺服器。依[探索規則](https://antigravity.google/docs/customization-discovery/?tab=cli)核對個人與工作區的 `.agents`、`AGENTS.md`、`GEMINI.md`、外掛和全域設定。
- [`--disable-slash-commands`](https://antigravity.google/docs/cli/reference/) 只限制列印模式的指令及技能展開。終端沙箱也不保證停用記憶。從[串流輸出](https://antigravity.google/docs/cli/headless/)核對 `init`、`step_update`、`result`，另看標準錯誤。需要的工具可能被拒絕，程序仍以 0 結束。[`/context`](https://antigravity.google/docs/cli/commands/context/) 可輔助檢查載入類別。這些資料不足以重建完整送出內容，目前也沒有從上述介面核實帳號記憶總開關。

### Pi

- [命令列](https://docs.pi.dev/latest/cli)可分別使用 `--agent-dir`、`--no-session`、`--no-approve`、`--no-context-files`。依條件加上 `--no-extensions`、`--no-skills`、`--no-prompt-templates`、`--no-mcp`、`--no-tools`。只[拒絕專案信任](https://docs.pi.dev/latest/security)仍可能讀取指令檔，另查工作階段目錄及系統提示來源。
- 若要核對用戶端送出的請求，可明確載入唯一一個受控的唯讀[觀察擴充](https://docs.pi.dev/latest/extensions)，固定其版本和載入順序。在 `before_provider_request` 核對提供者格式的內容、工具、前次回應引用與重試。明示 `-e` 的擴充仍能載入。只保留比對結果與摘要，避免記錄完整請求。連線可能只送差量，需核對先前狀態。無法據此查明提供者內部追加的內容。

## 核對隔離紀錄

[相容的人工表單判讀](Study/Scoring.cs)只驗六個欄位和 `evidenceRef` 是否有值。即使代碼對應的紀錄不存在，也可能回傳 `attested`。`check` 同樣只檢查指定目錄，不檢查上層指令。兩項都通過仍需獨立核對以下資料。

| 時點 | 可由控制端核對 | 無從確認時 |
| --- | --- | --- |
| 啟動前 | 本次批次與題包摘要、執行檔版本、獨立設定及儲存位置、工作目錄與其祖先、工具及掛載清單 | 缺少必要隔離時先修正，不以私人環境替用 |
| 首次送出與後續呼叫 | 比對內容與工具清單，檢查續接識別、記憶、額外指令、讀取事件及工具回傳。區分預覽、請求和輸出事件 | 只有參數或用量時，不能推定實際內容 |
| 帳號與服務 | 查對測試身分的設定、管理政策與當次生效範圍。本機記憶與服務端個人化分開記錄 | 相關狀態不可見時維持未知。沒有通用的 CLI 證明 |
| 結束後 | 驗證代碼能解析，紀錄屬於本次執行，摘要、時間順序和結束狀態一致 | 缺證據或關聯不明的紀錄不進主要比較，確認污染則排除並追查整組 |

建議依「用戶端可重建」「用戶端只看得到部分事件」與「已知有污染」三類分開統計，另列帳號與組織端的已確認範圍。即使能重建完整請求，也無法據此宣稱服務端完全沒有其他背景。必要的帳號證據不可取得時，在現有表單把 `accountMemoryOff` 保留為 `null`。這類結果可供排查環境或探索差異，不能據此認定乾淨盲測已通過。

可用同一題在隔離的本機預覽中，先放入無關的合成標記確認檢查能發現，再從乾淨快照重建並確認標記消失。若服務不提供預覽或請求觀察，註明可見範圍。這一步只校準檢查方式，不增加題數或模型觀察。不要把標記放入正式題包或私人記憶。

## 將來如何決定是否值得

先固定題包摘要、模型版本和推理設定、Agent CLI 版本、啟動設定、工具與預算。每題獨立配對，平衡執行順序。更換模型或 CLI 分組報告。A 與 B 觀察一般指引的增益，B 與 C 只比較七題，報告改善、相同及退步的逐題數目。兩組都答對，沒有增加成功交付的證據。只有 C 答對仍需重複驗證。若有訊號，再比較等長且移除關鍵資訊的條件。若測按需選用，保留所有已分派案例，包括未讀取的案例，避免只挑主動讀取者。

逐題保留額外提問、資料載入量、輸入與輸出 token、快取、工具次數、重試、執行與等待時間、失敗和可取得的實付成本。環境準備與每題成本分列。缺值保持未知。每份合格交付成本以整組成本除以通過且沒有多問的份數，分母為零時不計。兩組成功數有正差時，另算新增一份成功交付的增量成本。對照同一模型與同一計費條件，不跨供應商直接相加 token。

事先約定可接受的額外成本、時間與誤報上限。若只多引用規則、出現新誤用、改善無法重現或超過預算，保留既有設定。只有可靠的交付收益或成本節省才能支持下一階段選用試驗。八題適合初篩，無法直接決定所有語言、模型與安裝的發布策略。

## 八題的比較與回歸

| 問題 | 第一輪分母 | 主要判讀 |
| --- | --- | --- |
| 一般指引有沒有幫助 | A 與 B 最多八對 | 區分模型已有能力、開始答對、原本答對卻退步 |
| 指定提供診斷對照有沒有增益 | B 與 C 最多七對 | 只比較相同七題。分列交付、診斷範圍、誤報、多問和成本 |
| 不適用時會不會誤用 | A04 的 A 與 B | 只能觀察有沒有無據套用規則。這題沒有 C，也沒有主動選用紀錄 |

每次重複都先列出分派、完成、可用配對及排除原因。隔離不明或缺少一邊時，不能把另一邊當成完整配對。保留逾時、拒絕、重試與未交付的次數及成本，不能只報成功答卷。主指標可用 `passedWithoutExtra`。每個條件另報 `delivered`、`boundary` 與 `noFalseClaims`，避免把範圍說明改善當成多抓到缺陷。用「原本未通過、後來通過」減去「原本通過、後來未通過」，除以可比較的配對數，並保留逐題明細。配對數為零時不計。

以[原始摘錄](contexts/sources.json)和[題包產生方式](Study/Cases.cs)核對時，C 相較 B 增加一個 LF 和一條診斷。APDDD1015 三題每題增加 494 個 UTF-8 位元組，APDDD1029 四題每題增加 731 個，共 4,406 個。七題的題包總大小由 23,183 增至 27,589 個位元組，約增加 19.0%。實際 token、快取與時間須由同一執行端量測，不把步驟用量和已包含它們的整次用量相加。

回歸時保存原題、判準、參考資料、模型與 CLI 版本、隔離證據及逐題基線。用相同執行環境重跑原版與變更版，只改待驗證項目。對照表若已變動，另建候選快照，不能沿用兩次相同的舊摘錄。檢查原始檔與快照的差異可以發現刪改，重算歷史標註只能驗證計分。兩者都不能推論模型已退化。重複同一題能觀察穩定度，不會增加獨立題材。原本通過的題目變差或出現新誤報時，先核對隔離與版本，再重測相關配對。
