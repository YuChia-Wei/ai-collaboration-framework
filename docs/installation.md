# 安裝與選配說明

[回手冊首頁](README.md) · [Skill 目錄](skills/README.md) ·
[知識效果](knowledge-packages.md) · [Sub-agents](sub-agents.md) ·
[復原](recovery.md) · [Breaking reinstall](breaking-reinstall.md) · [RC4 舊版指令](installation-rc4.md)

本頁描述 Catalog 1／Engine 2 的安裝契約：engine 成員全部來自 `src/`，
安裝、subset 與重裝入口位於 `engine/src/tools/`；完整成員以所選套件的
`engine.json` 與 pin 為準，不含來源庫 build 工具。
請使用同一封存檔的 catalog、engine 與獨立選定的 pin。RC4 使用舊目錄，
不能混用本頁指令；其已發布位元組與[舊版說明](installation-rc4.md)維持原樣。

從 0.25.2 升級時，請先看 [0.25.3 升級指引](upgrade-0-25-3.md)。
從 0.25.1 升級時，另請看 [0.25.2 升級指引](upgrade-0-25-2.md)。
若已安裝 0.25.0，另請核對 [0.25.1 的變更](upgrade-0-25-1.md#升級前與套用時)。
下方以 0.25.3 為下載範例，線上說明依 `main` 更新。
若該版尚未公開，請依 [0.25.2 安裝手冊](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/v0.25.2/docs/installation.md)使用舊版。
自 v0.20.0 提供的暫時 macOS 安裝路徑見[平台說明](#8-平台與常見問題)。
請下載對應版本的 ZIP；舊版封存檔不會因本頁更新而取得新行為。

本手冊位於來源庫 `docs/`，不屬於安裝 payload。下載 archive 不需要 clone
來源庫；是否已有某個正式版本，請以實際公開 Release 為準。文件出現版本
範例不代表該 Release 已發布。以下下載範例只在所選公開 Release 存在時繼續。

流程是 **下載與校驗 → 選能力／知識／adapter → 組裝 subset → inspect／plan
→ apply → inspect → 另行初始化或執行所選 skill**。目前使用明確 JSON 與 CLI，
沒有互動式勾選安裝器。

```text
請依本手冊安裝我指定且已公開的 framework 版本。
目標專案是 <絕對路徑>；skills 選 <ID 清單>；adapters 選 <codex/claude>；
knowledge 選 <空清單或明選 engineering-common、dotnet、problem-frames>，名稱用 original。
先驗證所選版本的實際位元組，產生 plan 並列出增刪與衝突。
沿用已給的安裝授權；需要尚未決定的清理或規則採用時，提出精確變更。
安裝完成不代表已授權執行初始化、開發、提交或發布。
```

## 1. 先取得並驗證已發布封存檔

請先在 [GitHub Releases](https://github.com/YuChia-Wei/ai-collaboration-framework/releases) 核對版本，並依所選 ZIP 的 README 準備 Python 3.11 以上及 PyYAML 6.x。引擎以 `python -I -B` 執行。`-I` 會隔離目前工作目錄、使用者 site 與 `PYTHONPATH`，`-B` 禁止建立 `.pyc`。請先在要使用的 venv 中確認 `import yaml` 可用且主版本為 6。

下面完整範例使用 PowerShell 7（Windows）、Python 3.13 與短路徑；不需要 .NET SDK、
Docker 或本來源庫 checkout。要執行 record 型 skill 工具時，另依其手冊安裝
`jsonschema` 等 runtime 相依。`gh` 只用來下載公開 asset，也可從
[公開 Release 頁面](https://github.com/YuChia-Wei/ai-collaboration-framework/releases)
手動下載相同檔案。若使用 GitHub CLI，請先用 `gh auth status` 確認可用的登入狀態。

請在同一個 PowerShell 工作階段依序操作，讓後續步驟沿用已驗證的路徑。
已有相容環境時，將 `$PythonExe` 設為該環境的 Python 絕對路徑，直接檢查版本。
若另外建立 venv，先選擇尚未存在、可寫的目錄。

```powershell
py -3.13 -m venv C:\aicf\venv
if ($LASTEXITCODE -ne 0) { throw 'venv 建立失敗' }
$PythonExe = 'C:\aicf\venv\Scripts\python.exe'
& $PythonExe -m pip install 'PyYAML>=6,<7'
if ($LASTEXITCODE -ne 0) { throw 'PyYAML 安裝失敗' }
& $PythonExe -I -B -c 'import sys,yaml; print(sys.version); print(yaml.__version__)'
if ($LASTEXITCODE -ne 0) { throw '隔離 Python 無法載入依賴' }
```

以下凡是 `python -I -B`，若使用此 venv，請寫成 `& $PythonExe -I -B`。
不用啟用 venv 或修改 PowerShell execution policy。

已有 `uv` 管理的環境時，將 `$PythonExe` 指向該環境的 Python，先檢查套件位置。
如果隔離模式能載入正確版本，就可略過建立環境和安裝套件的步驟。

```powershell
uv pip show --python $PythonExe PyYAML
& $PythonExe -I -B -c 'import sys,yaml; print(sys.executable, yaml.__version__, yaml.__file__); sys.exit(yaml.__version__.split(".")[0] != "6")'
if ($LASTEXITCODE -ne 0) { throw '請先確認這個 Python 環境有 PyYAML 6.x' }
```

以下以 GitHub CLI 下載已選公開版本的 manifest，再下載其精確檔名。使用新的
短路徑保留這次產物，不覆蓋舊下載。先確認 Release 的來源、tag 與發布者符合
你的選擇；checksum 比對證明位元組一致，不代表 target 或 agent 驗收。

```powershell
$ReleaseTag = 'v0.25.3'
$ReleaseRoot = 'C:\aicf\v0253'
$ReleaseText = gh release view $ReleaseTag --repo YuChia-Wei/ai-collaboration-framework --json tagName,isDraft,isPrerelease
if ($LASTEXITCODE -ne 0) { throw '查詢失敗，請檢查版本、連線和 GitHub CLI 登入狀態' }
$Release = $ReleaseText | ConvertFrom-Json
if ($Release.isDraft -or $Release.isPrerelease -or $Release.tagName -cne $ReleaseTag) { throw '請確認正式版本與標籤' }
New-Item -ItemType Directory -Path $ReleaseRoot -ErrorAction Stop | Out-Null
gh release download $ReleaseTag --repo YuChia-Wei/ai-collaboration-framework --pattern 'release-manifest.json' --dir $ReleaseRoot
if ($LASTEXITCODE -ne 0) { throw 'Manifest 下載失敗；保留本次目錄' }
$Manifest = Get-Content -LiteralPath "$ReleaseRoot\release-manifest.json" -Raw | ConvertFrom-Json
$ArchiveName = [string] $Manifest.archive.name
$NamePattern = '^ai-collaboration-framework-' + [regex]::Escape($ReleaseTag) + '-[0-9a-f]{40}\.zip$'
if ($Manifest.source.tag -ne $ReleaseTag -or $ArchiveName -notmatch $NamePattern) { throw 'Manifest identity 不符' }
gh release download $ReleaseTag --repo YuChia-Wei/ai-collaboration-framework `
  --pattern $ArchiveName --pattern "$ArchiveName.sha256" --dir $ReleaseRoot
if ($LASTEXITCODE -ne 0) { throw 'Archive 下載失敗；保留本次目錄' }
$ArchivePath = Join-Path $ReleaseRoot $ArchiveName
$ExpectedArchiveHash = ((Get-Content -LiteralPath "$ArchivePath.sha256" -Raw).Trim() -split '\s+')[0]
if ($ExpectedArchiveHash -notmatch '^[0-9a-fA-F]{64}$' -or
    $Manifest.archive.sha256 -ne $ExpectedArchiveHash -or
    (Get-FileHash -Algorithm SHA256 $ArchivePath).Hash -ne $ExpectedArchiveHash) {
  throw 'ZIP checksum 不符；停止解壓縮與執行'
}
$PackageRoot = Join-Path $ReleaseRoot 'package'
Expand-Archive -LiteralPath $ArchivePath -DestinationPath $PackageRoot
if ((Get-FileHash -Algorithm SHA256 "$PackageRoot\engine-pin.json").Hash -ne $Manifest.engine_pin_sha256) {
  throw '獨立 manifest 與 engine pin 不符'
}
```

解壓後應有 `catalog/`、`engine/`、`engine-pin.json`、`content-hashes.json` 與
`README.md`。外部 manifest 保留 source/tag、archive hash 與 build provenance。
Local snapshot 的來源 SHA、版本標籤與證據另行核對，不會因本頁範例而成為
正式 Release；已驗證的本機候選可從其實際 `$PackageRoot` 接續第 2 節。

### 在 Linux 或 macOS 解壓

先在僅自己能存取的實體目錄核對同一版 manifest、ZIP 與校驗檔。確認
`source.tag`、`source.commit` 和 `archive.name` 對應到所選版本與檔案。
用 Linux 的 `sha256sum -c <ZIP檔名>.sha256` 或 macOS 的 `shasum -a 256 -c <ZIP檔名>.sha256`
核對下載，並與 `archive.sha256` 比對。**若不一致就停止。** 下例從該目錄執行，
假設 `$archive` 已設為核對過的 ZIP 檔名，使用能保留 Unix 權限的 `unzip`。

```sh
( set -eu
  : "${archive:?請先指定已驗證的 ZIP 檔名}"
  mkdir -m 700 package
  umask 022
  unzip -q "$archive" -d package
)
```

解壓成功後，使用 `sha256sum package/engine-pin.json`（Linux）或
`shasum -a 256 package/engine-pin.json`（macOS）與 manifest 的 `engine_pin_sha256` 比對，
通過後才使用引擎。若 `mode-drift` 阻擋組裝，請核對 manifest 中各路徑的 `mode`、
解壓工具與 `umask`。在新目錄保留原始權限重新解壓，避免遞迴變更所有檔案的權限。
請在目標平台依[平台與常見問題](#8-平台與常見問題)使用 `posix-permissions` 並重新組裝子集。

### .NET generation

要將 .NET 規範用於建置檢查，請參考[搭配 ArchPrecept](archprecept.md)。
可以直接在既有專案選用 Analyzer，無須先安裝下列程式碼生成工具。

本版 Framework ZIP 在 `generation/` 提供 .NET 範本、SnippetTool 與格式化腳本。
只安裝協作技能時可直接跳到[目錄規則](#2-目錄與工作目錄規則)。需要 .NET 工具時，可另行安裝至
既有專案。以下 `$PackageRoot` 是已解壓成品，`$ProjectRoot` 請填入既有專案的
實體絕對路徑（不可經過 symlink／junction）：

```powershell
$ProjectRoot = 'C:\projects\MyApp'
$GenerationInstaller = Join-Path $PackageRoot 'generation/install-generation.py'
if (!(Test-Path -LiteralPath $GenerationInstaller -PathType Leaf)) {
  throw '此成品沒有 generation 工具；請核對所選版本內容'
}
& $PythonExe -I -B $GenerationInstaller --project $ProjectRoot
if ($LASTEXITCODE -ne 0) { throw '生成工具安裝未完成；請依 JSON 診斷處理' }
```

此步驟使用 Python 3.11+，將完整工具包安裝到 `.ai/tools/dotnet-generation/`，
包含 `formatting/Format-Dotnet.ps1` 與使用說明。安裝器依同一份
`generation.json` 校驗、更新與復原套件。若舊安裝內容維持原樣，更新會以
腳本和說明取代舊 FormatTool 執行檔。既有 JSON 呼叫端需改用 SDK 參數與輸出。
腳本需要 PowerShell 7.3+ 和 PATH 上的 `dotnet`，並沿用工作區的 SDK 選擇
及 `.editorconfig`。在其他 shell 可直接執行 `dotnet format`。
[格式化腳本使用說明](../src/tools/dotnet/formatting/README.md)

先確認所選 Release 的資產清單與 manifest，並核對 Framework ZIP 內
`generation/generation.json` 列出的 RID、交付模式與檔案雜湊。三平台 Native AOT
交付包含 Windows x64（`win-x64`）、Linux x64（`linux-x64`）與 Apple silicon
（`osx-arm64`）。v0.23.0 等兩平台成品僅提供前兩個 RID，請使用各版本實際提供的成品。
`native-aot` 的 SnippetTool 內含啟動所需的 .NET runtime 支援。維護者也可
明確選擇使用 host runtime 的 framework-dependent CoreCLR 比較版。
範本註冊、生成與建置仍需明確執行，開發主機須先安裝 .NET 10 SDK。
目錄式／nupkg 註冊、自訂與復原指令見成品的 `generation/README.md` 或來源交付指南。

若 Release 提供對應 RID 的獨立執行檔，先依同列的 `.sha256` 核對。Apple silicon
執行檔名為 `SnippetTool-<version>-osx-arm64`，ZIP 內對應的檔案是
`generation/snippets/osx-arm64/SnippetTool`。獨立下載時，請從同版 Framework ZIP 的
`generation/snippets/<RID>/snippets/` 取得片段資料，將整個 `snippets/` 目錄放在
執行檔旁。Linux 與 macOS 若缺少執行權限，可在核對後為檔案加上 `chmod +x`。
在 macOS 可先用 `--version` 確認啟動，再用 `--request` 查詢片段清單。

[#582](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/582) 的
macOS arm64 成品來自限期 Actions 試用；[#637](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/637)
追蹤三平台交付。macOS 原生驗證使用 macOS 26 arm64 runner。請以所選成品的
驗證結果和 Release 資產判定可用性；Intel Mac、最低 macOS 版本以及瀏覽器下載後
的 Gatekeeper 驗收仍無對應結論。
[來源交付指南](../src/knowledge/dotnet/tooling/generation/DELIVERY.md)

| 工具 | Windows x64 | Linux x64 | macOS arm64 | SDK 比對規則 |
| --- | --- | --- | --- | --- |
| SnippetTool | 支援 | 支援 | 三平台成品有 `osx-arm64` 時可用 | 建置產生的專案需要 .NET 10 SDK |
| Format-Dotnet.ps1 | 需要 PowerShell 7.3+ | 需要 PowerShell 7.3+ | 需要 PowerShell 7.3+ | 依工作區選擇的 SDK 執行 `dotnet format` |
| RefactorTool | 支援 | 三平台成品支援 glibc x64 | 三平台成品支援 Apple silicon | 同架構的穩定版 .NET 10 SDK |

### 安裝 RefactorTool

在 0.25.3，RefactorTool 是獨立下載項目。Framework ZIP 和 `install-generation.py`
都不會安裝它。只用重構工具時，可以直接從本節開始。請先確認正式版已公開，
選擇原生平台並安裝**同架構的穩定版 .NET 10 SDK**。在方案目錄執行 `dotnet --version`，
確認 `global.json` 等設定實際選到 10.x。只安裝 Runtime 無法載入工作區。
若 Extract Interface 回報 `sdk_mismatch`，在方案及每個載入專案的目錄分別執行
`dotnet --info`，核對選用的 SDK 目錄是否相同。子目錄的 `global.json` 可能選到另一套 10.x SDK。

| 平台 | RID | 0.25.3 執行檔 |
| --- | --- | --- |
| Windows x64 | `win-x64` | `RefactorTool-0.25.3-win-x64.exe` |
| Linux x64（glibc） | `linux-x64` | `RefactorTool-0.25.3-linux-x64` |
| macOS Apple Silicon | `osx-arm64` | `RefactorTool-0.25.3-osx-arm64` |

從可信任的同一版 Release 取得 `release-manifest.json`、上述執行檔、對應的
`RefactorTool-0.25.3-<RID>-notices.zip` 與這兩項的 `.sha256`。Windows 的授權檔名不含 `.exe`。
`v0.25.2` 只提供 Windows x64，且沒有 Move Namespace。若自動化程式會解析 manifest，
請按 `standalone_tools` 的檔名取用，清單格式由 `framework-release-assets/6` 升至 `/7`。

以下使用 PowerShell 7 與 GitHub CLI，在私人工作目錄下載並驗證工具。
先用 `gh auth status` 核對登入狀態，把 `$Rid` 換成上表的值。若不使用 CLI，也可從
[公開 Release](https://github.com/YuChia-Wei/ai-collaboration-framework/releases) 手動下載前述檔案。
下載目錄和 .NET 解壓快取是兩個位置。範例在首次啟動前將本工作階段的
`DOTNET_BUNDLE_EXTRACT_BASE_DIR` 指到私人目錄下的新子目錄。核對失敗請停止，保留檔案供檢查。

```powershell
$Repo = 'YuChia-Wei/ai-collaboration-framework'
$Tag = 'v0.25.3'
$Rid = 'win-x64'
$Version = $Tag.Substring(1)
$InfoText = gh release view $Tag --repo $Repo --json tagName,isDraft,isPrerelease
if ($LASTEXITCODE -ne 0) { throw '查詢失敗，請檢查版本、連線和 GitHub CLI 登入狀態' }
$Info = $InfoText | ConvertFrom-Json -ErrorAction Stop
if ($Info.isDraft -or $Info.isPrerelease -or $Info.tagName -cne $Tag) { throw '請核對正式版本' }
$Stem = "RefactorTool-$Version-$Rid"
$Binary = if ($Rid -eq 'win-x64') { "$Stem.exe" } else { $Stem }
$Notices = "$Stem-notices.zip"
$ToolRoot = (New-Item -ItemType Directory -Path "./$Stem-download" -ErrorAction Stop).FullName
gh release download $Tag --repo $Repo --dir $ToolRoot --pattern release-manifest.json `
  --pattern $Binary --pattern "$Binary.sha256" --pattern $Notices --pattern "$Notices.sha256"
if ($LASTEXITCODE -ne 0) { throw '下載失敗' }
$Index = Get-Content -LiteralPath "$ToolRoot/release-manifest.json" -Raw -ErrorAction Stop | ConvertFrom-Json -ErrorAction Stop
if ($Index.source.tag -cne $Tag -or $Index.version -cne $Version -or
    $Index.schema -cne 'framework-release-assets/7') { throw '請核對 manifest 與版本' }
foreach ($Name in $Binary, $Notices) {
  $Entry = @($Index.standalone_tools | Where-Object { $_.name -ceq $Name })
  $File = Get-Item -LiteralPath (Join-Path $ToolRoot $Name) -ErrorAction Stop
  $Sum = (Get-Content -LiteralPath "$ToolRoot/$Name.sha256" -Raw -ErrorAction Stop).Trim() -split '\s+', 2
  if ($Entry.Count -ne 1 -or $File.Length -ne $Entry[0].size -or $Sum[1] -cne $Name -or
      $Sum[0] -notmatch '^[a-fA-F0-9]{64}$' -or $Sum[0] -ne $Entry[0].sha256 -or
      (Get-FileHash -LiteralPath $File.FullName -Algorithm SHA256 -ErrorAction Stop).Hash -ne $Sum[0]) {
    throw "驗證失敗 $Name"
  }
}
$Tool = Join-Path $ToolRoot $Binary
if (!$IsWindows) {
  chmod u+x "$Tool"
  if ($LASTEXITCODE -ne 0) { throw '無法設定執行權限' }
}
$env:DOTNET_BUNDLE_EXTRACT_BASE_DIR = (New-Item -ItemType Directory -Path "$ToolRoot/cache" -ErrorAction Stop).FullName
& $Tool --version
if ($LASTEXITCODE -ne 0) { throw '請檢查平台、執行權限與 .NET 安裝' }
```

使用其他 shell 時，在下載目錄核對兩份檔案的大小和雜湊與 manifest 相符。
Linux 可用 `sha256sum -c <校驗檔>`，macOS 可用 `shasum -a 256 -c <校驗檔>`。
兩份都通過後再執行 `chmod u+x <執行檔>`。首次啟動前，請確認預設快取只有自己能寫入，
或在私人目錄中執行 `mkdir -m 700 cache`，成功後用 `export DOTNET_BUNDLE_EXTRACT_BASE_DIR="$(pwd -P)/cache"`
指定快取。接著執行 `./<執行檔> --version`。
保留授權檔。啟動時 Roslyn 與 BuildHost 會解至 .NET bundle 快取，請使用私人目錄。
macOS 原生 CI 涵蓋 Apple Silicon 的啟動與重構，未涵蓋 Intel Mac、公證或瀏覽器下載後的 Gatekeeper 流程。
請使用實體路徑，例如在 macOS 使用 `/private/tmp` 下的私人目錄，避免經過 `/tmp` 符號連結。

[搬移一個型別](upgrade-0-25-3.md#搬移一個型別)示範如何用 `$Tool` 調整命名空間。
套用 Rename、Extract Interface 或 Move Namespace 前，請備份、審閱計畫，並暫停其他寫入程序。
Linux 和 macOS 的檔案鎖只約束配合鎖定的程式。工具會複查路徑、檔案身分與內容，
仍無法保證多檔同時完成。遇到 `partial_failure` 請保留計畫和結果，逐檔比對後再復原。
其他參數及復原細節見 [RefactorTool 使用說明](../src/tools/dotnet/refactoring/README.md)。

### 忽略可重新取得的工具檔案

生成工具包包含多平台執行檔與可重新取得的產物。建議由專案自行加入以下 `.gitignore`
規則，並以版本控制保存自訂來源、所選 release 與 checksum 的重建說明：

```gitignore
/.ai/tools/dotnet-generation/
/.ai/tools/.dotnet-generation-*
```

安裝器不修改 `.gitignore`。Framework 的 `.ai/framework.lock` 與 `inspect`
不追蹤這份生成工具安裝。請以 `generation.json` 的 `version`、`source_commit` 核對
所選成品。新 clone 需依重建說明重新安裝，更新時也要另行執行此步驟。

## 2. 目錄與工作目錄規則

所有 CLI 路徑都必須使用既有的絕對直接目錄，且 `project`、`engine`、`candidate`、`scratch`、`staging`、`recovery` 彼此不能重疊或互為父子。`scratch` 與 `staging` 唯一可共用同一個目錄。不可將 output/scratch 放回來源工作樹或 catalog 下。

Engine 2 在所有支援平台都採用保守的 240 UTF-16 code units 完整路徑上限，並檢查操作時的暫存與復原路徑。`.NET` 知識包的最長檔名會讓深層暫存根目錄超出此限制。建議把封存、candidate、scratch、staging 與 recovery 放在短根目錄，例如 `C:\aicf\v0253`。可從 plan 的 `path_budget` 讀回估算。

各階段責任、根角色與中間布局的計算方式，見[路徑預算與拒絕處理](path-budgets.md)。
超限診斷指出階段、根角色、實際 UTF-16 計量及下一步；復原仍須保留原 operation
與原始路徑，不能直接搬移目錄來繞過限制。

具體例子：Fable 的 v0.19.0 全選測量中，含 `.NET` 知識的最長 payload 相對
路徑為 138 個 ASCII 字元。derive 會加上 `\subset-<32 hex>\payload\`，共 49 個
字元，因此沒有結尾分隔符的 output root 最多約 `240 - 49 - 138 = 53`
個 UTF-16 code units。這是該版本與選擇的路徑估算，不是所有 candidate 的固定
上限或安裝證明；非 BMP 字元需計為兩個 code units，scratch、project、staging
及 recovery 的實際路徑也要各自通過預檢。選更短的根目錄可保留餘裕。

所有可攜 CLI 都從其檔案位置解析引擎或 bootstrap；以絕對 script 路徑呼叫時，呼叫端的目前工作目錄不影響封存內容選取。`maintain_framework.py` 的 `engine_root` 必須剛好等於該 script 所在封存的 `engine` 根目錄。

## 3. 檢視 catalog 與選擇規格

目前沒有一個「列出 catalog」的互動式 CLI。請讀取 `catalog/metadata/catalog.json` 檢視 components 與 presets，並讀取 `catalog/metadata/build.json` 取得 catalog identity 與兩個 digest。本來源 catalog 的 skills 見[skill 目錄](skills/README.md)（包括明確標示的實驗性能力，選取前請先核對），另有五個知識包、六個 sub-agent 角色及 Codex/Claude adapters；既有下載成品以其 catalog 為準。知識與角色都是明確選配，不能由 preset 名稱推定。

```powershell
$Catalog = Get-Content -Raw "$PackageRoot\catalog\metadata\catalog.json" | ConvertFrom-Json
$Catalog.components | Select-Object kind,id,version
$Catalog.adapters | Select-Object id,version,template,members
$Catalog.presets | Select-Object id,version,skills,knowledge,sub_agents,adapters
Get-Content -Raw "$PackageRoot\catalog\metadata\build.json"
```

`components` 不包含 skill adapters；可用 adapters 在同一份 catalog 的頂層
`adapters`。Preset 或專案 selection 的 `adapters` 是選擇結果，不能據此判定
完整 ZIP 沒有其他 adapter。通用 ZIP 內的 `catalog/adapters/claude/` 與
`catalog/adapters/codex/` 保存模板，derive 才依 selection 產生 runtime entries，
apply 才寫入目標的 `.claude/skills/` 與 `.agents/skills/`。

套件 README 的 classification 由打包來源身分產生；是否已公開仍須核對該版本
GitHub Release 的 draft／prerelease 狀態及資產 checksum。`build.json` 與
`release-manifest.json` 的 `publication: not-performed` 記錄建置階段，
不表示後續尚未公開。舊 v0.21.0 README 保留 snapshot／rc.N 共用文案，
不能單憑該段將已公開的非 prerelease 版本判為開發快照。

手動選擇檔的副檔名可以自行命名，但內容必須是 JSON；YAML 會被 `derive-subset.py` 以 `invalid-json` 拒絕。selection 必須含下列封閉欄位，陣列須依字典序排列：

從該 archive 的實際 raw bytes 建立 pin，不沿用舊版 hash 或只替換版本字串。
以下產生一份只選 init、不選知識的有效 JSON；請按需求修改已排序的 ID 清單。

```powershell
$CatalogBuild = Get-Content -LiteralPath "$PackageRoot\catalog\metadata\build.json" -Raw | ConvertFrom-Json
$CatalogIdentity = [string] $CatalogBuild.identity
$Desired = [ordered]@{
  selection_version = 2
  catalog = [ordered]@{
    identity = $CatalogIdentity
    catalog_sha256 = (Get-FileHash -Algorithm SHA256 "$PackageRoot\catalog\metadata\catalog.json").Hash.ToLowerInvariant()
    files_sha256 = (Get-FileHash -Algorithm SHA256 "$PackageRoot\catalog\metadata\catalog-files.json").Hash.ToLowerInvariant()
  }
  skills = @('ai-context-init'); knowledge = @(); adapters = @('claude','codex')
  bindings = @(); skill_naming = 'original'
}
$Selection = Join-Path $ReleaseRoot 'selection.json'
if (Test-Path -LiteralPath $Selection) { throw '請選擇新的 selection 檔名，保留既有選擇' }
[IO.File]::WriteAllText($Selection, ($Desired | ConvertTo-Json -Depth 100), [Text.UTF8Encoding]::new($false))
```

選 sub-agents 時改用 selection version 3 並明列已排序的 `sub_agents`，見
[角色安裝說明](sub-agents.md)。Version 2 不會隱含安裝角色。來源中的
[selection schema](../src/distribution/schemas/selection.schema.json)供核對；實際
catalog 與配對 engine 的閉包才是這次操作的依據。

`skill_naming` 選 `original` 時，入口使用原始 Skill ID。選 `prefixed` 時，入口加上 `aicf-` 前綴。
`--preset` 預設採用 `original`，可用 `--skill-naming` 覆寫。
使用 `--selection` 時，名稱模式由儲存的 selection 決定。

**第 1 版 selection** 沒有 `skill_naming` 欄位，入口預設帶 `aicf-`。
要在第 2 或第 3 版 selection 保留原命名方式，請明寫 `"skill_naming": "prefixed"`。
例如兩個舊實作技能合併後，`skills` 填 `code-implementer`，實際入口是 `aicf-code-implementer`。
lock 中的 adapter metadata 在兩種模式下都可能列出 `prefix: "aicf-"`，
請核對 selection 與實際入口名稱。

修改 `skills` 為你要的 canonical IDs；[skill 目錄](skills/README.md)
可逐一挑選。只用 Claude 時填 `"adapters": ["claude"]`，兩者都用填
`["claude", "codex"]`；這裡是 JSON 欄位內容，不是 YAML selection 範例。
多數技能可獨立安裝。若技能宣告必要相依，須一併選取，例如 `workflow-board-experimental` 需要 `workflow-records`。

目前來源的 `problem-frame-author` 是 **Experimental，明確選配**；下列所有
presets 都不預選它，`complete` 也不代表全選實驗性技能。已發行／RC 成品
保留各自的 catalog 行為，不由此來源文件改寫。需要作者時，使用上面的完整
JSON selection，將 `problem-frame-author` 加入已排序的 `skills`，再以
`derive-subset.py --selection` 產生 candidate；只選作者時用
`skills = @('problem-frame-author')`，其餘必要 pin／欄位保持實際 catalog 值。
明確選配是安裝選擇；已安裝時，現有專案決策或本次 CBF／problem-frame 目的
即可沿用，不需每次重新要求使用者說出 skill 名稱或確認選用。snapshot 寫入
仍須遵守原操作的目標寫入授權。

一般規格與 `spec-compliance-validator` 可單獨使用。只有明確選 CBF 結構結果
才需要實際 owner 操作或真實 supplied result；缺少兩者時回報結構層
`unavailable`，不自動安裝作者、不以文字閱讀充作結構成功。

既有目標若已明選作者，可在升級的新 catalog pin 下保留 selection 中的
`problem-frame-author`。preset 的變更不會自行重寫目標 selection；若改用新
preset 重建 selection，必須明確加回作者才能保留。先檢查維護 plan 與 diff，
再按本指南既有維護流程套用；此來源變更不自動移除套件或刪除 CBF 紀錄。

以下十一個 preset 的預設 knowledge 選擇皆為空。點選名稱可查看來源宣告中的 `version` 與完整選擇；安裝既有 Release 時，以該版 catalog 為準。

| Preset | 能力範圍 | Adapter |
| --- | --- | --- |
| [`lesson-minimal`](../src/profiles/lesson-minimal.yaml) | 只有 lesson-author（1） | Codex |
| [`knowledge`](../src/profiles/knowledge.yaml) | adr-author、lesson-author（2）；名稱不代表知識套件 | Codex |
| [`work-management`](../src/profiles/work-management.yaml) | pr-author、orchestrator（2） | Codex |
| [`context-maintenance`](../src/profiles/context-maintenance.yaml) | auditor、governance（2） | Codex |
| [`project-initialization`](../src/profiles/project-initialization.yaml) | ai-context-init（1） | Claude、Codex |
| [`engineering`](../src/profiles/engineering.yaml) | 需求、領域模型、軟體架構、規格、測試設計、診斷、實作與驗證（10） | Codex |
| [`source-repository`](../src/profiles/source-repository.yaml) | 工程與記錄／編排 skills（14） | Codex |
| [`collaboration`](../src/profiles/collaboration.yaml) | 工程與記錄／編排 skills，無 context 三項（14） | Codex |
| [`complete`](../src/profiles/complete.yaml) | collaboration 加 auditor、governance；不含 init、engineering-policy、ui-ux-designer、user-story-author、workflow-records、workflow-board-experimental、實驗性 problem-frame-author（16） | Codex |
| [`sub-agents`](../src/profiles/sub-agents.yaml) | 六個角色，不含 skills | Codex |
| [`sub-agents-claude`](../src/profiles/sub-agents-claude.yaml) | 六個角色，不含 skills | Claude |

Preset 的精確 ID 陣列以下載 catalog 為準；若要基於 preset 增減 skill、
knowledge 或 adapter，改用完整 JSON selection，勿以 preset 名稱猜測內容。

若使用的 catalog 已包含 [ui-ux-designer](skills/ui-ux-designer.md)，可在
`skills` 明選該 ID，保留所需的 adapter。此能力不預選於任何 preset，
單獨使用時 `knowledge` 與 `bindings` 可留空，不必安裝瀏覽器工具。

## 4. 選擇 skill 與選擇知識是兩個獨立決定

目前來源宣告的可選知識包如下；既有下載成品請核對其 catalog，來源版本
不代表該成品已更新，也不授權自動升級已安裝專案。

| 知識包 | 版本 | 相依性 |
| --- | --- | --- |
| `engineering-common` | `0.5.0` | 無 |
| [testing](testing.md) | `0.1.0` | 無。可單獨整理一般測試交接、變異測試、E2E、資料與證據。 |
| [rust](rust.md) | `0.1.0` | 無。可獨立選用，無須變更其他技術組合。 |
| `problem-frames` | `0.1.0` | 無；明選方法包，沒有 CBF 工具 |
| `dotnet` | `0.3.16` | 必須同時選 `engineering-common@0.5.0` |

舊 `dotnet-backend` selection 不會自動 alias 到 `dotnet`。升級前請依
[知識套件遷移說明](knowledge-packages.md#從-dotnet-backend-遷移到-dotnet)
核對 package／resource IDs 與自有引用，保留既有規則 profile，讓引擎重新產生 lock。

引擎不會自動補上遺漏的相依性。選 `dotnet` 而未選 `engineering-common` 會在組裝前以 `dependency-closure` 拒絕。另一方面，所有 skill 都可以只選自己而不選知識；缺少 optional 知識會以 `unavailable` 表示其知識增強能力不可用，不會使子集組裝失敗。

`derive_subset` API 與 `derive-subset.py` 的成功 JSON 結果都包含 `unavailable`
陣列，沿用 resolver 的逐項診斷；沒有缺口時為 `[]`。例如 skill 的項目包含
consumer `package`、`consumption`、缺少的 resource IDs `missing` 與 `status`。
這是本次選配的診斷輸出，不寫入 desired selection、lock 或 artifact identity，
也不代表已安裝、執行 skill 或採納知識規則。

以下是常用的 `knowledge` 選擇。單獨使用測試知識可填 `["testing"]`。
.NET 專案要加測試知識可填 `["dotnet", "engineering-common", "testing"]`。
只用 Rust 知識可填 `["rust"]`。兩個獨立包也可選 `["rust", "testing"]`。
詳見[依任務選用測試與語言知識](knowledge-packages.md#依任務選用測試與語言知識)。

```json
"knowledge": []
```

```json
"knowledge": ["engineering-common"]
```

```json
"knowledge": ["dotnet", "engineering-common"]
```

以上是欄位片段，必須放回完整 selection object 才能作為 CLI 輸入。

### 已宣告會受知識缺少影響的 skill

下列 skill 的 package metadata 宣告 optional `knowledge_consumption`。若未安裝對應包，該表列出的作業無法使用該包的規則、標準或範例，應在 skill 操作結果中保留為 unavailable，而不要假設有完整技術指引。

| Skill | `engineering-common` 缺少時 | `dotnet` 缺少時 | 缺少 `problem-frames` |
| --- | --- | --- | --- |
| `requirement-author` | `explore`／`draft`／`normalize` 選定方法的 coverage 不可用 | 沒有直接宣告 .NET binding | `explore`／`draft`／`normalize` 的明選 Problem Frames 方法不可用 |
| `test-designer` | `design`、`review` 的 SbE、BDD 與 GWT 交接指引不可用 | `design`、`review` 的 .NET 測試規範、正式 Test Spec 與 Gherkin 儲存指引不可用 | 無直接 consumption |
| `code-reviewer` | `review` 的共通規則目錄與 GWT 交接指引不可用 | `review` 的 .NET design-by-contract、aggregate、repository、test、use-case standards 不可用 | 無直接 consumption |
| `domain-model-designer` | explore/design/review 的選定模型與 BDD 方法不可用 | design/review 的 aggregate／DbC 覆蓋不可用；explore 不選 .NET | 無直接 consumption |
| `software-architect` | design/review 的選定架構方法不可用 | design/review 的 building blocks／DbC／messaging／usecase／structure 不可用 | 無直接 consumption |
| `user-story-author` | plan/draft/normalize/review 的選定 SbE 與 discovery/formulation 不可用 | 無直接 .NET binding | 無直接 consumption |
| `spec-author` | draft/normalize 的選定 SbE、BDD/DDD 方法與 authoring boundary 不可用 | 無直接 .NET binding | `draft`／`normalize` 的明選 Problem Frames 方法不可用 |
| `code-implementer` | `implement` 的共通規則及協調實作時的 GWT 交接指引不可用 | .NET 規範與工具指引不可用 | 無直接 consumption |

另外，`test-designer` 的 `design` 與 `review`、`code-reviewer` 的 `review`、
`code-implementer` 的 `implement` 可分別選用 `testing` 和 `rust`。缺少其中一包，
只影響該包的覆蓋。兩者都沒有規範性規則，也不預選執行工具。
原先透過共通包讀取一般交接或變異測試方法的專案，請先處理[測試資源的綁定遷移](#測試資源的綁定遷移)。

未列於上表的 skills 沒有直接宣告上述知識包的 knowledge consumption；這不表示任務無需
目標專案的領域、規則、事實或其他所選能力。

## 5. 僅組裝候選子集

沿用第 1 節的 `$PackageRoot`、`$ReleaseRoot` 和 `$PythonExe`。手動選擇時另需第 3 節寫好的 `$Selection`。
先執行下面的共用設定，再選 **A 或 B 其中一種**。每次組裝都要使用新的空目錄，且不能與專案、引擎或 catalog 重疊。

```powershell
$CatalogRoot = Join-Path $PackageRoot 'catalog'
$EngineRoot = Join-Path $PackageRoot 'engine'
$CatalogIdentity = (Get-Content "$CatalogRoot\metadata\build.json" -Raw | ConvertFrom-Json).identity
$OutputRoot = Join-Path $ReleaseRoot 'candidate-output'
$ScratchRoot = Join-Path $ReleaseRoot 'candidate-scratch'
New-Item -ItemType Directory -Path $OutputRoot, $ScratchRoot -ErrorAction Stop | Out-Null
$DeriveTool = Join-Path $EngineRoot 'src\tools\derive-subset.py'
$CommonArgs = @(
  '--catalog-root', $CatalogRoot, '--catalog-identity', $CatalogIdentity,
  '--engine-pin', "$PackageRoot\engine-pin.json",
  '--output-root', $OutputRoot, '--scratch-root', $ScratchRoot
)
```

**A．使用自己的選擇檔**。這會保留檔案指定的技能、轉接器與命名方式。

```powershell
& $PythonExe -I -B $DeriveTool @CommonArgs --selection $Selection
if ($LASTEXITCODE -ne 0) { throw '子集組裝失敗，請先處理診斷' }
```

**B．使用現成組合**。以下範例只選初始化技能，提供 Codex 及 Claude 入口。
若要用 Codex 評估與維護既有規範，可將組合改為 `context-maintenance`，在此版同為 `0.1.0`。

```powershell
& $PythonExe -I -B $DeriveTool @CommonArgs --preset project-initialization --preset-version 0.1.0 --skill-naming original
if ($LASTEXITCODE -ne 0) { throw '請檢查該版 catalog 中的組合 ID 與版本' }
```

組裝成功只表示所選資源已實體產生；`installation` 與 `behavioral_validation`
仍是 `not-performed`。實際安裝與操作需接續執行並保留各自結果。

## 6. 知識的採納與 bindings

組裝選擇後仍須實際 apply，才會把知識 bytes 寫入 `.ai/core/knowledge/<package>/`。
它不會自行建立或覆寫目標專案的根 `AGENTS.md`、專案政策、技術選擇或啟用設定。
要讓技術知識成為目標操作可讀取的受約束輸入，目標擁有者還要做以下採納：

1. 在 selection 的 `bindings` 明確選擇 resource、使用目的與 selector；要作為 `normative-rule` 使用時，必須列出 resource 的 rule IDs 與目標 authority 檔案的 SHA-256。
2. 以包含該 bindings 的 selection 重建 candidate，讓 digest 與 candidate identity 改變。
3. 安裝後以 lock SHA-256 與同一組 authority allowlist 讀取已安裝資源；authority 位元組或 selector 改變就必須重新選擇並審閱。
4. 由目標專案擁有者決定那些資源是否適用。引擎只驗證 identity、resource、authority hash 與未漂移狀態，並不推論語意適用性。

因此，「安裝 knowledge」和「將其當成目標的規範」是兩個獨立動作。沒有 bindings 的 knowledge 仍可作為 package 內容存在，但不會自動成為目標專案規則。

例如，已選 `code-reviewer` 與 `engineering-common`，想把共通 catalog 當作
`src/` 下 C# review 的**參考知識**，可以將以下 object 放進 selection 的
`bindings` 陣列。這個範例沒有採用 normative rules，也沒有宣稱測試覆蓋：

```json
{
  "id": "common-review-reference",
  "package": "engineering-common",
  "resources": ["engineering-rule-catalog"],
  "use_as": "knowledge",
  "selector": {
    "capabilities": ["review"],
    "operations": ["review"],
    "path_prefixes": ["src"],
    "technology_profile": null,
    "file_types": ["cs"],
    "execution_modes": ["direct"]
  },
  "authorities": [],
  "required_rule_ids": [],
  "required_for_coverage": false
}
```

先依自己的目標調整 selector；檔案存在不會自動決定 technology profile。
若改用 `normative-rule`，`required_rule_ids` 必須是所選 resource 的實際
rule IDs，`authorities` 必須提供目標採納文件的相對 `path`、實際 raw
`sha256` 與可定位決策的 `selector`。不能用空清單或虛構 hash 取代。
例如本機檔案的 raw hash 可由 `Get-FileHash -Algorithm SHA256 <實際檔案>`
取得並轉成小寫；這只證明 bytes，仍須由專案 owner 決定語意是否適用。

完整 closed schema 位於
[Binding／Selector／Authority](../src/distribution/schemas/contracts.schema.json)。
新增、修改、撤回 binding 都需要新的 selection／candidate 和 plan；
不要直接修改 managed lock 或 knowledge 副本。

## 7. 檢查、計畫、套用與復原

`engine/src/tools/maintain_framework.py` 是固定的 JSON stdin API：沒有命令列選項，只有 `inspect`、`plan`、`apply`、`recover` 四個 operation。呼叫形式如下；request 必須含 `api_version: 2`、`operation`、`project_root`、`engine_root` 與完整 `engine` pin（`engine-pin.json` 的內容）。

```powershell
# 已有完整 request.json 時才使用此呼叫方式。下方新專案教學會自行建立請求。
Get-Content -Raw (Join-Path $ReleaseRoot 'request.json') |
  & $PythonExe -I -B "$PackageRoot\engine\src\tools\maintain_framework.py"
```

下列是 PowerShell 7 的完整教學範例。先在**全新且空白**的暫存專案使用它，確認目標擁有者的 selection、candidate 與 maintenance 宣告都正確後，才以相同 `inspect → plan → apply → inspect` 順序處理既有專案。範例從實際 derive 產物的 `metadata/build.json` 讀取 candidate identity，而不是手動抄寫它；`engine-pin.json` 本身就是 `engine` 物件，不能再取 `.engine`。

```powershell
# 此範例故意使用一個新的空目錄；不要把它指向既有 consumer 專案。
$TutorialRoot = "C:\aicf\t-" + [guid]::NewGuid().ToString('N').Substring(0,8)
# 沿用前面校驗過的 $PackageRoot、$PythonExe 和第 5 節的輸出目錄。
$EngineRoot = Join-Path $PackageRoot 'engine'
$CandidateOutputRoot = $OutputRoot
$ProjectRoot = Join-Path $TutorialRoot 'project'
$ScratchRoot = Join-Path $TutorialRoot 'scratch'
$StagingRoot = Join-Path $TutorialRoot 'staging'
$RecoveryRoot = Join-Path $TutorialRoot 'recovery'

New-Item -ItemType Directory -Path $ProjectRoot,$ScratchRoot,$StagingRoot,$RecoveryRoot -ErrorAction Stop | Out-Null
if (@($ProjectRoot,$ScratchRoot,$StagingRoot,$RecoveryRoot | ForEach-Object { Get-ChildItem -LiteralPath $_ -Force }).Count -ne 0) {
  throw 'Tutorial roots must be empty and mutually disjoint.'
}

# 使用第 1 節確認可載入 PyYAML 的同一個 Python。
$MaintenanceTool = Join-Path $EngineRoot 'src\tools\maintain_framework.py'
$Engine = Get-Content -LiteralPath (Join-Path $PackageRoot 'engine-pin.json') -Raw | ConvertFrom-Json
$Candidates = @(Get-ChildItem -LiteralPath $CandidateOutputRoot -Directory | Where-Object Name -like 'subset-*')
if ($Candidates.Count -ne 1) { throw 'Select exactly one derive-subset output directory.' }
$CandidateRoot = $Candidates[0].FullName
$CandidateIdentity = (Get-Content -LiteralPath (Join-Path $CandidateRoot 'metadata\build.json') -Raw | ConvertFrom-Json).identity

function Invoke-AicfMaintenance([object] $Request) {
  $Wire = $Request | ConvertTo-Json -Depth 100 -Compress
  $EvidenceId = [guid]::NewGuid().ToString('N')
  [IO.File]::WriteAllText((Join-Path $TutorialRoot "$EvidenceId-request.json"), $Wire, [Text.UTF8Encoding]::new($false))
  $Text = $Wire | & $PythonExe -I -B $MaintenanceTool
  $MaintenanceExitCode = $LASTEXITCODE
  [IO.File]::WriteAllText((Join-Path $TutorialRoot "$EvidenceId-response.json"), ($Text -join "`n"), [Text.UTF8Encoding]::new($false))
  if ($MaintenanceExitCode -ne 0) { throw "Maintenance operation failed: $Text" }
  return $Text | ConvertFrom-Json -Depth 100
}

$InspectRequest = [ordered]@{
  api_version = 2; operation = 'inspect'; project_root = $ProjectRoot; engine_root = $EngineRoot
  engine = $Engine; candidate_root = $CandidateRoot
}
$Before = Invoke-AicfMaintenance $InspectRequest
if ($Before.outcome -ne 'inspected' -or $Before.details.managed_state -ne 'uninstalled') {
  throw 'The tutorial project is not empty/uninstalled; do not apply this plan.'
}

$PlanRequest = [ordered]@{
  api_version = 2; operation = 'plan'; project_root = $ProjectRoot; engine_root = $EngineRoot; engine = $Engine
  candidate_root = $CandidateRoot; candidate_identity = $CandidateIdentity; expected_lock_sha256 = $null
  mode_policy = 'windows-inventory-only'; scratch_root = $ScratchRoot; staging_root = $StagingRoot; recovery_root = $RecoveryRoot
  durability = [ordered]@{ declared_by = 'target-owner'; declaration_reference = 'approved isolated tutorial'; failure_domain = 'process-termination' }
  protected_inputs = @(); project_data_action = 'none'; project_edits = @()
}
$Plan = Invoke-AicfMaintenance $PlanRequest
if ($Plan.outcome -ne 'planned') { throw 'Plan was not produced.' }
$Plan.plan_sha256             # Read this exact value; it binds the following apply.
$Plan.plan.maintenance_scope  # Review the exact sorted affected capabilities.
$Plan.plan.delta              # Review adds/changes/removes before writing.
$Plan.plan.preserved_unknown  # Preserve this result; do not delete unknown files to force an apply.

# 先確認計畫，再由目標負責人確認受影響的工作階段、工具與外部寫入者都已停用。
$Answer = Read-Host '已審閱計畫並停用上述範圍的所有使用者與工具？輸入 APPLY 才繼續'
if ($Answer -cne 'APPLY') { throw '已停在規劃階段，尚未套用' }
$MaintenanceConfirmedUtc = (Get-Date).ToUniversalTime().ToString('o')
Write-Host "Maintenance declared at UTC $MaintenanceConfirmedUtc for: $($Plan.plan.maintenance_scope -join ', ')"
$ApplyRequest = [ordered]@{}
$PlanRequest.GetEnumerator() | ForEach-Object { $ApplyRequest[$_.Key] = $_.Value }
$ApplyRequest.operation = 'apply'
$ApplyRequest.expected_plan_sha256 = [string] $Plan.plan_sha256
$ApplyRequest.maintenance = [ordered]@{
  declared_by = 'target-owner'; declaration_reference = 'approved isolated tutorial'
  affected_capabilities = @($Plan.plan.maintenance_scope)
  sessions_stopped = $true; tools_stopped = $true; external_writers_stopped = $true
}
$Applied = Invoke-AicfMaintenance $ApplyRequest
if ($Applied.outcome -ne 'applied') { throw 'Apply did not reach applied; retain recovery evidence and inspect.' }

$After = Invoke-AicfMaintenance $InspectRequest
if ($After.outcome -ne 'inspected' -or $After.details.managed_state -ne 'managed-bytes-consistent') {
  throw 'Post-apply inspection did not prove managed-byte consistency.'
}
$After.details.owned          # Installed files and hashes.
```

此範例僅宣告 process-termination 的失敗範圍與 Windows inventory 模式，
沒有宣稱斷電 durability、Linux mode bits 或 recovery 驗收。`maintenance` 的三個
停止欄位只能在實際沒有其他 session／tool／writer 使用該 scope 時填 `true`。

這個範例的 `project_data_action: "none"` 與空的 `project_edits` 不會編輯目標業務資料。對既有專案，先以 `inspect` 和 `plan` 讀回 lock、`delta`、`preserved_unknown` 與 protected inputs；任何 marker、drift、未知衝突或未審閱的 removal 都是停止條件，不能以手動遞迴刪除來取得「乾淨」結果。

### 安裝寫入邊界

安裝／更新／重裝只能處理可驗證 ownership 的 payload，以及明列、審閱且
pin before／after bytes 的必要安裝設定與導覽。`.dev` 或其他 target-owned
spec、requirement、lesson、ADR、workflow、design、assessment 紀錄不是安裝資料。
額外的自訂 skill、references、設定與 runtime entries 預設保留，無須先補登記。
位於 `.ai`、已 commit 或與新版內容相同，都不代表 installer 擁有它。
受管內容缺失或被修改時回報 drift（包括已 commit 的刪除／修改）；unowned
destination collision 即使 bytes 相同也拒絕。重裝不是自動修復缺失檔案的捷徑。

目前 `project_edits.path` 僅接受以下精確路徑：

- `AGENTS.md`、`AGENTS.zh-TW.md`、`CLAUDE.md`、`README.md`、`README.en.md`
- `.ai/INDEX.MD`、`.ai/project/installation.json`（舊布局遷移時用 `.ai/custom/installation.json`）
- `.agents/skills/README.md`、`.claude/skills/README.md`
- `.codex/config.toml`、`.claude/settings.json`

編輯已保存的 selection 時，依目前解析出的布局選用搬移前的路徑，兩個路徑不能互換。
舊版接受的其他 project edits 現在回報
`project-edit-boundary`，須另由專案編輯處理；request 欄位、API 與 lock 版本不變。
清單不是可整份重設的授權。必須逐項保留既有團隊規則、自訂 skill 引用與設定，
僅修改已審閱的安裝差異。其他位置的 selection／導航仍可由專案自行維護，
不因未列入 paired edit 清單而失去保護。復原既有 operation 使用原先精確配對
engine／journal；不要用新 engine 或改 journal 來規避路徑限制。

準備 plan 時分開列出 owned 增刪、額外 preservation pins、明確 project edits、
衝突及無法驗證的 ownership。不需要將全部自訂資源／歷史紀錄加入 request。
重裝退役舊 lock 時，不在新 candidate 的舊受管檔案須明確清除或保留，不能漏列。
明確保留後即退出新安裝管理，runtime entry 仍可能被發現；參閱
[重裝檔案處置與回應欄位](breaking-reinstall.md#選定-baseline-與檔案處置)。
完成後依這次風險核對 Git 差異與重要自訂內容 raw bytes；來源測試與檢查清單
不等於實際專案已通過更新驗收。

自訂 skill／AI 資源應依目標專案既有的 authoring 與 runtime 慣例選擇位置，
保留 project ownership；`.ai/core` 是 framework managed output，不能當成
自訂 authoring 位置。需要讓人或 agent 找到新資源時，維護專案既有 index／
reading map 與必要相依連結，不要把任意 custom ID 加進 catalog selection 或
手改 lock。沒有既定慣例時，先由專案 owner 選定位置與導覽方式。導覽登記不代表
runtime 已發現、啟用或採用該資源；沒有登記也不會使既有資源失去安裝保護。
本修補版未新增強制 registry、全歷史補登或自訂套件安裝功能。

- `inspect` 是唯讀檢查，回報 `uninstalled`、`managed-bytes-consistent`、`drift` 或 `recovery-needed`，但 `project_readiness` 一律是 `not-assessed`。
- `plan` 是唯讀預覽，不配置 operation directory、不取得 writer lock、不宣告 caller quiescence。它需額外提供 `candidate_root`、`candidate_identity`、`expected_lock_sha256`、`mode_policy`、`scratch_root`、`staging_root`、`recovery_root`、`durability`、`protected_inputs`、`project_data_action: "none"`、`project_edits`。回傳的 `plan_sha256` 必須是後續 apply 的精確輸入。
- `apply` 是實際寫入。它以相同 plan 欄位加上 `expected_plan_sha256` 與新鮮 `maintenance` 宣告，並在 writer lock 下重新計算 plan。maintenance 的 `affected_capabilities` 必須與 plan 的排序 scope 完全相同，且 `sessions_stopped`、`tools_stopped`、`external_writers_stopped` 都必須確實為 `true`。套用前應先由專案擁有者審閱 plan、衝突、protected inputs 與候選來源。
- `recover` 只處理一份精確保留的 operation，需提供原 `operation_root`、`operation_sha256`、`direction`（`finish` 或 `restore`）、當前 lock/marker hashes 及新鮮 maintenance 宣告。它不是一般性修復或 cleanup 工具。

此 API 沒有名為 `validate` 或 `upgrade` 的 operation。候選及安裝完整性分別由 `derive-subset`、`inspect` 與 plan/apply 讀回檢查；它們不能代替下游的建置、測試、runtime 或 agent acceptance。升級是「組裝新的 selection/candidate → inspect 既有 lock → plan 差異 → 經授權 apply」的程序，不是單一命令。

**v0.19.1 → v0.20.0 已知限制：** 2026-10-19 使用兩個正式發布 ZIP 的
Windows 隔離實測中，v0.19.1 的 skill 安裝以原版引擎檢查正常，但 v0.20.0
引擎在讀取舊安裝時回報 `unsupported-adapter`；Codex-only、Claude-only
及兩者並用的最小案例皆停在 inspect／plan，未進入升級 apply。
v0.20.1 修正舊 adapter template 的相容性驗證，保留原始 digest 比對；
支援的 v0.19.1／v0.20.0 安裝仍使用上述 inspect／plan／apply 程序。
請使用完整所選版本 archive 的 engine 與 pin，保留原 lock、安裝檔案與原版 engine；
不要改寫 hash、混用模板或刪除 lock 來繞過檢查。已發布的 v0.20.0 archive
維持原樣，升級至 v0.20.0 的上述限制不會因文件更新而消失。

既有安裝若只有 `.ai/custom/`，新 engine 的 `plan` 會在 `project_layout` 列出
應搬移的目錄、已登錄 skill／sub-agent 原稿及其原封相符的 native 投影改寫、
以及 lock 路徑與雜湊轉換。請以搬移前的實際路徑提交保護輸入和 saved selection
編輯。核對後的 `apply` 透過同一安裝操作更新受管檔案、將資料移至 `.ai/project/`，
並讀回更新後的 lock。兩個目錄同時存在時須先由專案 owner 釐清。未登錄文件與
未知檔案隨目錄搬移，保留原始位元組。若某項改寫會變更保護輸入的位元組，
計畫會拒絕該衝突。選擇中的知識 authority 仍指向舊目錄時，由 owner 另行協調
該 binding。

若專案只有舊目錄且沒有安裝 lock，先審閱並完成
[獨立目錄遷移](sub-agent-management.md#升級與客製協調)，再計畫首次安裝。
獨立遷移已有接受的計畫但尚未完成時，須以原計畫續作，才能開始安裝或升級。
完成後保留遷移收據及實際狀態供首次安裝核對。

若搬移前中斷，可用原 engine 與 maintenance record `recover finish` 或
`recover restore`。目錄已更名後，須用同一個 record 及目前 lock／marker 的
原始 SHA-256 執行 `recover finish`，完成路徑改寫和鎖定資料更新。

取消選配技能或知識時，建立不含該元件的新 selection，再用 `plan` 審閱
`remove` 和 `preserved_unknown`。沒有單獨的 `uninstall` 命令。

例如，撤除 `.agents/skills/test-designer/SKILL.md` 時，先區分兩種情況。

- 同層若有不屬於舊清單、也不占用新檔位置的一般檔案（如 `owner.md`），
  安裝器可撤除受管檔案並保留它。撤除前先記下檔案路徑與 SHA-256。
  撤除後用 `inspect` 核對受管清單，再從原路徑讀回檔案並比對 SHA-256。
  已取消選配的目錄可能留在原處，卻不再列入 `inspect` 的掃描範圍。
- 撤除範圍內若有可能被用戶端發現的未知子目錄、額外的 `SKILL.md` 或連結，
  計畫會阻擋撤除。受管檔案漂移或新檔位置被占用也要先釐清。
  保留原始內容，勿遞迴刪除目錄以繞過檢查。

`reinstall-framework.py` 是另一條 Git-backed breaking reinstall 路徑，要求完整
quiescence、乾淨 Git baseline、明確 cleanup/preservation pins 與可恢復的 content。
一般升級或取消選配請沿用前述流程。

### 工程政策與主機切換

若所選 catalog 含 [engineering-policy](skills/engineering-policy.md)，可獨立選配。
沿用團隊原有決策與拒用設定，另比對版本、摘要與覆寫。每次切換工作樹或主機都要
重新確認所需能力。參閱[工程政策與跨入口重構升級案例](engineering-policy-upgrade.md)。

### 升級後整合公開需求規則

requirement-author 0.2.6、user-story-author 0.2.4、ai-context-init 0.2.6
與 software-development-orchestrator 0.5.1 的來源指引已包含公開需求與工作紀錄的界線。
目前來源版本見 [Skill 目錄](skills/README.md)。實際使用須核對所選成品的 catalog、
engine、pin 與已安裝版本。未選配的 skill 不會因升級自動加入。

| 對象 | 更新與採納方式 |
| --- | --- |
| 已選配的受管理 skill 與 native entry | 依 derive／inspect／plan／apply 更新，讀回 lock 與完整資源；有 drift／碰撞時先處理，不手改 managed 檔案。 |
| 新專案的根入口 | 另行執行初始化，[依現有事實與已選機制建立入口](skills/ai-context-init.md#根入口要留下什麼)。安裝本身不會產生根文件或採納新規則。 |
| 已有 AGENTS／自訂政策的專案 | 套件升級後，由已授權的 context governance 或目標維護流程合併規則；不能把 initialize／refresh 當整份範本更新器。 |

既有專案的整合須檢查：

1. 讀取目前根入口、公開需求撰寫規則、授權與交接的 workflow 位置，確認
   ownership、既有客製內容及允許修改的範圍。
2. 在原本的規則 owner 位置替換「授權或交接必須貼進 Issue」等矛盾指令。
   明列授權與交接使用 workflow，不能以 Issue 正文或留言替代；保留功能
   盤點、設計討論、需求修訂、相依與完成／待完成／延後的功能摘要。
3. 保留其他團隊規則與未知內容；既有自訂 skill 如重疊，先比較再明確決定
   採納與路由，不因安裝新版而自動切換或覆寫。可用既有 skill 管理流程；
   沒有該工具時維持目標既有方式，不能假稱完成自動合併。
4. 讀回實際差異、入口連結及雙語語意。分開記錄「套件已更新」、「專案規則
   已整合」及「runtime 已載入／行為已驗證」；檔案完整性不能代替後兩者。

若 workflow 機制不可用，保留未完成紀錄／交接狀態，不改存 Issue 系統。
初始化不擁有既有根文件；若明確選用 installer 的 project-edit 配對操作，
仍須提供精確 before／after bytes 並遵守上節寫入邊界，不可整份重設。

### 升級後檢查專案自有的規格與測試規範

套件升級不會改寫專案自有指南或已採用的規則。既有規範可能仍要求跨 context
一律寫正式 Test Spec、固定 requirement → production spec → test spec 文件順序，
或每份設計至少一個成功及失敗案例。專案負責人應檢查目前權威來源，明確決定
保留或調整；新套件的較彈性指引不會自動取代這些專案規則。

負責人明確採納調整後，才由已授權的 `ai-context-governance` 或專案維護流程
在規則 owner 位置調和舊文與入口，保留其他客製內容；未採納前保留差異及待決事項。
這與更新 managed skill 分開，也不授權自動修改下游文件。大量既有 Test Spec 可
先原地引用建立流程索引，優先跨功能、共用數量及順序敏感流程，按需維護時逐段遷移，
保留案例 ID、版本與證據。參閱[產品行為說明書指南](product-behavior-manual.md)。

### 既有 managed 安裝的調整

1. 保留舊 selection、下載的 catalog／engine、目前 lock 和 recovery records。
   先 inspect；有 drift 或 recovery marker 就處理該狀態，不進行下一次 apply。
2. 編輯 project-owned selection 中的 skills／knowledge／adapters／bindings，
   由所選新版本重新 derive。專案可以選用 `.ai/project/installation.json`
   保存 selection，來源庫自己採此位置；它不是必須存在的固定設定檔。
   本教學 `project_edits: []` 不會自動複製該檔，actual desired selection
   仍保存在 managed `.ai/framework.lock`。不要手動改 lock 代替新 candidate。
3. `expected_lock_sha256` 改成**實際現有 lock 的 raw hash**，不能沿用初裝
   範例的 `null`：

   ```powershell
   $ExpectedLockHash = (Get-FileHash -Algorithm SHA256 (Join-Path $ProjectRoot '.ai/framework.lock')).Hash.ToLowerInvariant()
   $PlanRequest.expected_lock_sha256 = $ExpectedLockHash
   ```

4. 從**舊 lock 的全部 `project_inputs`** 開始審閱下一次的保護集合，逐一決定
   保留或撤銷。保留且不修改的檔案，以目前 raw bytes 的 `{path, sha256}` 放入
   按 path 排序的 `protected_inputs`；`sha256: null` 只表示必須不存在。
   要修改的允許檔案改用精確 `project_edits`，同一路徑不要同時列入兩者。
   binding authority 也會進入下一份 pin 集合；不要把 managed payload 列為
   project-owned protected input。省略持續生效的舊 pin 不會刪檔，但會撤銷該檔後續的 drift
   保護；`managed-bytes-consistent` 本身不能證明專案 pins 已保留。
5. 更新 saved selection 時，先檢查是否有 `expanded_from`。有就先按
   [從舊 preset 升級](#從舊-preset-升級)選擇來源，再核對 catalog 的三個欄位及明選 IDs。
   只把舊 saved selection 列為 protected input，不會讓它符合新的 candidate：
   不一致仍以 `saved-selection-binding` 拒絕，應提交已審閱的 project edit。
6. 用新的 request 重做 plan，審閱 `delta`／衝突／`preserved_unknown`、
   `plan.project_inputs` 與頂層 `diagnostics`。支援本提醒的 engine 會以
   `project-input-omitted` 逐一列出不再進入下一份 lock 的舊 path；部分或全部
   撤銷都會列出。它是成功 `planned` 回應中的非阻擋提醒，不代替 owner 的決定，
   也不改寫精確 plan hash；舊 archive 不會因本文件更新而新增提醒。
   空的 `preserved_unknown` 仍須另比對[自訂檔案基準](#空預覽與自訂檔案基準)。
   舊 pin 與已提交現況不同時，先依[專案檔範例](#已提交的專案檔與舊-pin-不同)核對。
7. 確認真實 maintenance scope 已停用後，以新的 `plan_sha256` apply，再 inspect。
   另外讀回 `.ai/framework.lock` 的 `selection.desired` 與 `project_inputs`，
   逐一核對預期 path 集合、每個 hash 與磁碟 raw bytes；如發生 layout migration，
   依 plan 中的 relocation 核對 `.ai/custom/` → `.ai/project/`，不能把搬移誤判成撤銷。

#### 從舊 preset 升級

檢查專案保存的 selection，或從舊 lock 複製 `selection.desired` 到工作目錄。
若有 `expanded_from`，引擎會核對 preset 的 ID、版本、`catalog_identity` 和
`preset_sha256`。即使 preset 同名同版，換了 catalog 仍可能因舊的來源紀錄出現
`preset provenance mismatch`。請依專案要保留的選擇走下列其中一條路。

- **採用新版 preset**。依[第 5 節 B](#5-僅組裝候選子集)指定新 catalog 實際提供的
  `--preset`、`--preset-version` 和原有的 `--skill-naming`。從候選子集的
  `metadata/selection.json` 取出 `desired`，保留新產生的 `expanded_from`。
  逐項比對原選擇。重新展開不會帶入專案自訂的 bindings 或其他調整。
  若需保留這些差異，請改走下一條路。
- **保留專案自訂選擇**。只在工作副本移除選填的 `expanded_from`，更新下節的三個
  catalog 欄位，依[入口遷移表](#改用-code-implementer)調整 `skills`，去重後按
  ordinal 順序排列。核對命名、adapters、知識包、綁定與權威來源，以及原有的
  `sub_agents`、`model_resolution`（如有）。依第 5 節 A 以 `--selection`
  重新組裝，不要手填新版 preset 的來源紀錄。

兩條路都要核對最終選擇與候選子集的 `desired`。若要更新專案保存的檔案，依下節
準備 `project_edits`。原始檔案與 lock 留待已審閱的計畫套用時更新。

#### 精確更新 saved selection 的 catalog pins

新版本的 `catalog.identity`、`catalog.catalog_sha256`、`catalog.files_sha256`
都須取自同一份已驗證 archive。保留原選擇中的其他欄位，明確處理本頁下方的
退役 IDs、bindings 與新選擇；升級不會替使用者自動加裝替代 skill。
以下 Python 範例限未帶 `expanded_from` 的明選檔。它只替換這三個 JSON 字串值，
保留其他 bytes，包括 CRLF、空白與 UTF-8 編碼，避免換行轉換或 JSON 重新序列化。
配對 engine 的 JSON reader 只接受 UTF-8、無 BOM；範例對 BOM／其他編碼、
重複欄位或非預期原始 hash 停止處理，不會悄悄轉碼。

將以下程式存到操作者指定的工作目錄。參數依序為 saved selection、新 catalog
目錄、已讀回的原始 SHA-256、既存 staging root。它不修改目標檔案；輸出物件
供 `project_edits` 使用，並印出 before／after hashes：

```python
import hashlib, json, re, sys
from pathlib import Path
selection, catalog_root, expected, staging = sys.argv[1:]
source = Path(selection)
raw = source.read_bytes()
digest = lambda b: hashlib.sha256(b).hexdigest()
if digest(raw) != expected:
    raise ValueError("saved selection raw hash changed")
if raw.startswith((b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")) or b"\x00" in raw:
    raise ValueError("saved selection must already be UTF-8 without BOM")
text = raw.decode("utf-8")
if text.encode("utf-8") != raw:
    raise ValueError("encoding roundtrip changed bytes")
def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result
before = json.loads(text, object_pairs_hook=unique)
if "expanded_from" in before:
    raise ValueError("expanded_from present: expand the new preset or prepare a reviewed custom selection")
root = Path(catalog_root)
pins = {
    "identity": json.loads((root / "metadata/build.json").read_bytes())["identity"],
    "catalog_sha256": digest((root / "metadata/catalog.json").read_bytes()),
    "files_sha256": digest((root / "metadata/catalog-files.json").read_bytes()),
}
blocks = list(re.finditer(r'"catalog"\s*:\s*\{[^{}]*\}', text))
if len(blocks) != 1 or set(before["catalog"]) != set(pins):
    raise ValueError("expected one closed catalog object")
block = blocks[0]
body = block.group()
for key, value in pins.items():
    pattern = r'("' + key + r'"\s*:\s*)"[^"\\]*"'
    body, count = re.subn(pattern, lambda m: m[1] + json.dumps(value), body)
    if count != 1:
        raise ValueError("expected exactly one catalog field: " + key)
new_text = text[:block.start()] + body + text[block.end():]
after = new_text.encode("utf-8")
parsed = json.loads(new_text, object_pairs_hook=unique)
if parsed != {**before, "catalog": pins}:
    raise ValueError("unexpected selection change")
# Outside the catalog object, the exact bytes must be identical.
if (new_text[:block.start()] != text[:block.start()] or
        new_text[block.start() + len(body):] != text[block.end():]):
    raise ValueError("unexpected byte substitution")
after_hash = digest(after)
objects = Path(staging) / "objects"
objects.mkdir(exist_ok=True)
object_path = objects / after_hash
if object_path.exists():
    if object_path.read_bytes() != after:
        raise ValueError("existing content object differs")
else:
    with object_path.open("xb") as stream:
        stream.write(after)
if digest(object_path.read_bytes()) != after_hash or source.read_bytes() != raw:
    raise ValueError("content or original selection changed")
print(json.dumps({"before_sha256": expected, "after_sha256": after_hash,
                  "after_content_ref": "objects/" + after_hash}))
```

在已確認的 resolved layout，例如 `.ai/project/installation.json`，把輸出的三個
欄位加上 `path` 放入 `project_edits`。先從該 staging object 衍生 candidate
（使用 `--selection <staging>/objects/<after_sha256>`），再以相同 staging root
plan／apply；engine 會檢查 saved selection 的 after-state 與 candidate 是否相同。
若另有 preset、退役 IDs 或綁定變更，請先審閱工作副本的完整差異。
`project_edits` 的 `before_sha256` 始終取自專案磁碟上的原始檔，不能沿用範例
讀取工作副本時印出的原始 hash。用最終 bytes 計算 `after_sha256`，把相同內容存到
`objects/<after_sha256>` 並以此相對路徑填入 `after_content_ref`。從該物件重新
組裝候選子集，產生 plan 後不要修改物件。
保留其他舊 pins 的操作範例如下（`$OldLock` 是 apply **前**的 raw lock 解析結果）：

```powershell
$OldLock = Get-Content -LiteralPath (Join-Path $ProjectRoot '.ai/framework.lock') -Raw | ConvertFrom-Json -Depth 100
$EditedPaths = @($PlanRequest.project_edits | ForEach-Object path)
$PlanRequest.protected_inputs = @($OldLock.project_inputs |
  Where-Object { $_.path -cnotin $EditedPaths } |
  ForEach-Object {
    $Actual = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $ProjectRoot $_.path)).Hash.ToLowerInvariant()
    if ($Actual -ne $_.sha256) { throw "Project input drift: $($_.path)" }
    @{ path = $_.path; sha256 = $Actual }
  })
```

舊 lock 的 `project_inputs` 已採 engine 要求的 canonical path 順序；篩選時保留
該陣列順序，不使用 PowerShell 依文化／大小寫規則的 `Sort-Object` 重排。`-cnotin`
按精確大小寫比對編輯路徑；新增 entries 時也須依 engine 的 ordinal 順序調和。
這是保留全部未編輯舊 pins 的起點；明確撤銷、變更 authority 或新增 protected
inputs 時，先調和 expected 集合再 plan。完成後從 lock 和檔案讀回，不以回傳
exit code 或 managed 檔案數代替 pin／selection 核對。

#### 保護到何時

支援 `operation_only` 的新引擎可在一般安裝或升級時明確選擇文件的保護期間。
先用已驗證的同一版引擎與 pin。舊引擎可能拒絕新欄位或新 lock，保留原引擎與復原資料。
舊 lock 沒有這個欄位時，原有釘選視為持續有效。不可從副檔名推定團隊的採用決定。

- **一般文件**。若團隊只需要在升級期間保護 `AGENTS.md` 及譯本，照常把兩個實檔的
  原始摘要放進 `protected_inputs`。若有已審閱的改寫，該檔改用 `project_edits`。
  在 plan request 加入 `"operation_only": ["AGENTS.md", "AGENTS.zh-TW.md"]`，
  依路徑排序、不重複。這份名單只能包含實際保留的專案檔案，不能包含 binding authority
  或框架、用戶端的設定目錄。沒有明選的釘選仍會持續驗證。
- **同一份文件是規範依據**。若 `AGENTS.md` 被選為某條規則的 authority，
  列入 `operation_only` 會遭拒。變更內容須重新審閱受影響的 binding 與規則，
  更新 selection 中的 authority hash，重新 derive、plan、apply，再讀取該資源。
  `read_installed_resources(project, lock_sha256, authorities, resource=("common", "index"))`
  示範指定一個套件與資源 ID。請換成實際值，提供所有引用該資源的 binding 所需的精確
  authority 清單。沒有相關 binding 時傳空陣列。全部讀取仍會檢查所有 binding。
- **升級舊安裝**。先用完整舊 pins 規劃（若遇差異先做下方核對），對照 `details.input_scope` 中的
  `persistent`、`authority`、`operation` 和 `review_previous_pin`。後者提醒核對原保護目的。
  無法確認的路徑保留原 pin。若有已核准的歷史差異，用下方範例先產生新 request。
  確認只需當次保護的路徑後才填入名單，重做 plan，核對其他 pin 無遺漏。
  舊版撤銷 pin 的流程仍會提醒 `project-input-omitted`，請勿用省略來代替分類。

apply 沿用完全相同的名單和新計畫雜湊。在完成核對或復原前，不要變更檔案。
讀回 lock 的 `project_inputs` 與 `operation_only`，核對當下 bytes。
完成後，只有列為當次保護的一般文件可直接由 Git 維護，無須跟著更新 lock。
下次安裝需重新選擇範圍並核對最新 bytes。空陣列或未傳欄位時，保留的 pins 皆持續驗證。

#### 空預覽與自訂檔案基準

帶 candidate 的 `inspect.details.unknown` 和 `plan.plan.preserved_unknown`
只觀察舊／新受管成員所宣告的套件範圍及父路徑，不是專案清單。例如
`.ai/core/skills/reviewer/` 受管，不代表同層的 `.ai/core/skills/team-review/`、
`.agents/skills/team-review/` 或 `.codex/agents/team-review.toml` 已列入預覽；
原生角色的未知檔案也不由這個預覽盤點。套用時清理空目錄會在七個固定受管根目錄內
保留未知內容，可能回報更多 `preserved-unmanaged-path`。兩次觀察的範圍不同，
後者亦非完整盤點，不能由空陣列、診斷數量或成功 exit code 推定自訂內容完整。

先從專案 Git、技能／角色登錄及用戶端設定選出要保留的**明確檔案路徑**，
包含索引及其引用的自訂入口。用 `git status --short --untracked-files=all -- <選定路徑>`
核對未提交檔，記下 baseline commit。將清單存為專案外的 `custom-paths.json`，例如：

```json
[".agents/skills/README.md", ".agents/skills/team-review/SKILL.md", ".codex/agents/team-review.toml"]
```

以下程式另存為 `custom-baseline.py`。執行
`python -I -B custom-baseline.py capture <project> <custom-paths.json> <baseline.json>`
保存原始位元組與摘要；套用後將 `capture` 改為 `verify`，用同一清單和基準逐項核對。
基準須存於專案外的新檔，另保留舊 lock、選擇與 request／response。
此例只讀明選的一般檔案，不遞迴探索目錄或追蹤連結；其他路徑先交由 owner 核對。

```python
import base64, hashlib, json, stat, sys
from pathlib import Path
mode, project, names_file, baseline_file = sys.argv[1:]
if mode not in {"capture", "verify"}:
    raise ValueError("expected capture or verify")
root = Path(project).resolve(strict=True)
baseline = Path(baseline_file).absolute()
if baseline.parent.resolve(strict=True).is_relative_to(root):
    raise ValueError("baseline must be outside the project")
names = json.loads(Path(names_file).read_bytes())
if not names or len(names) != len(set(names)):
    raise ValueError("expected unique explicit file paths")
rows = []
for name in sorted(names):
    parts = name.split("/")
    if (Path(name).is_absolute() or "\\" in name or ":" in name
            or any(p in {"", ".", ".."} for p in parts)):
        raise ValueError("expected project-relative path")
    path = root
    for part in parts:
        path = path / part
        if (path.is_symlink() or path.resolve(strict=True) != path
                or not path.is_relative_to(root)):
            raise ValueError("linked or aliased path")
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("expected a regular file")
    raw = path.read_bytes()
    rows.append({"path": name, "sha256": hashlib.sha256(raw).hexdigest(),
                 "base64": base64.b64encode(raw).decode("ascii")})
if mode == "capture":
    with baseline.open("x", encoding="utf-8") as stream:
        json.dump(rows, stream, ensure_ascii=False, indent=2)
elif rows != json.loads(baseline.read_bytes()):
    raise ValueError("custom paths or bytes changed; review the saved baseline")
print(mode, len(rows))
```

套用後確認每個預期檔案仍存在、摘要與原始位元組相同；明確授權的修改另比對審閱後內容。
對照 `preserved-unmanaged-path`，調查基準未包含的項目，並核對索引與角色引用。
缺檔、來源不明或有非預期差異時，保留操作與基準，停止後續採用並依
[復原指引](recovery.md)處理，不把刪除未知檔案當作清理方式。

#### 已提交的專案檔與舊 pin 不同

假設專案自有的 `AGENTS.md` 在安裝後已有兩次團隊提交，舊 lock 仍記錄安裝時摘要。
上方 PowerShell 範例應在差異處停止。`managed-bytes-consistent` 只證明受管內容，
不能核准這個專案差異。

1. 保存目前 lock 的 raw bytes，讀出舊 `project_inputs` 中該 path／摘要。
   用 `git log --follow -- AGENTS.md`、`git show <commit> -- AGENTS.md` 及
   `git diff <安裝基準commit> HEAD -- AGENTS.md` 核對提交來源、差異及採用決定，
   再確認 working tree 沒有額外修改。可用 Python 的
   `subprocess.check_output(["git", "cat-file", "blob", "<commit>:AGENTS.md"])`
   讀歷史 bytes 並算 SHA-256；CRLF／Git filter 可能令 blob 與磁碟不同，
   不可假設 blob 摘要等於當時磁碟摘要。證據不足就停止，不接受新 hash。
2. owner 確認目前檔案應原樣保留後，記下舊摘要、提交、差異、採用理由及
   **審閱當下磁碟 raw bytes 的新摘要**。受管檔案漂移須先處理，不適用此流程。
3. 以下簡例限**無 `project_edits`、pin 路徑集合不變** 的 plan。
   先在專案外的 `plan-request.json` 將 `protected_inputs` 設為保存舊 lock 的完整
   `project_inputs` 陣列，保留原順序；這份尚含舊摘要的離線草稿不可直接送去 apply。
   另存以下程式為 `reviewed-pins.py`，以
   `python -I -B reviewed-pins.py <project> <old-lock-copy> <plan-request.json> <new-request.json> <approved-AGENTS-sha256>`
   輸出新 request；輸入、輸出 request 與舊 lock 副本都放專案外。它保留其他 pin 的拒絕條件，
   不寫專案或 lock。若另有 saved selection edit，按前節排除該 edit 路徑並調和完整集合，
   不直接套用此簡例。請先停止寫入者，使用已由 inspect 驗證的 lock 副本與直接絕對根路徑。

```python
import hashlib, json, os, re, stat, sys
from pathlib import Path
project, old_file, request_file, output_file, approved_hash = sys.argv[1:]
root = Path(project)
request = json.loads(Path(request_file).read_bytes())
if (not root.is_absolute() or root.resolve(strict=True) != root
        or request["project_root"] != str(root) or not root.is_dir()):
    raise ValueError("confirm the same direct absolute project root")
def project_bytes(name):
    path = root
    for part in name.split("/"):
        if part in {"", ".", ".."} or "\\" in part or ":" in part:
            raise ValueError("invalid project path")
        path = path / part
        info = path.lstat()
        if (stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400
                or path.resolve(strict=True) != path or info.st_dev != root.stat().st_dev):
            raise ValueError("expected a direct project path")
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("expected a single regular file")
    with path.open("rb") as stream:
        current = os.fstat(stream.fileno())
        if not os.path.samestat(current, info) or not stat.S_ISREG(current.st_mode):
            raise ValueError("project input changed")
        return stream.read()
digest = lambda raw: hashlib.sha256(raw).hexdigest()
old_raw = Path(old_file).read_bytes()
if project_bytes(".ai/framework.lock") != old_raw:
    raise ValueError("lock changed since review")
old = json.loads(old_raw)
if request["operation"] != "plan" or request["project_edits"]:
    raise ValueError("example requires a plan without project edits")
pins = {row["path"]: row["sha256"] for row in old["project_inputs"]}
if "AGENTS.md" not in pins or re.fullmatch(r"[0-9a-f]{64}", approved_hash) is None:
    raise ValueError("expected existing AGENTS.md pin and reviewed raw SHA-256")
if request["protected_inputs"] != old["project_inputs"]:
    raise ValueError("reconcile additional or withdrawn pins separately")
pins["AGENTS.md"] = approved_hash
for name, expected in pins.items():
    if digest(project_bytes(name)) != expected:
        raise ValueError("project input changed since review: " + name)
request["expected_lock_sha256"] = digest(old_raw)
request["protected_inputs"] = [{"path": n, "sha256": pins[n]} for n in sorted(pins)]
with Path(output_file).open("x", encoding="utf-8") as stream:
    json.dump(request, stream, ensure_ascii=False, indent=2)
```

4. 用同一份已驗證 engine／pin 重新 `plan`。核對 `plan.project_inputs` 的完整 path／摘要，
   沒有意外省略舊 pins，並檢查 candidate 的 `selection.desired.bindings[*].authorities`。
   若 `AGENTS.md` 也是 authority，只替換 `protected_inputs` 還不夠：須重新審閱採用的規範，
   明確更新 project-owned selection 的 authority，再 derive candidate、plan。
   保留 `binding-unresolved`／`saved-selection-binding` 等拒絕，不默默解除 authority。
5. 審閱新計畫、停止真實 writers，以新的 `plan_sha256` 走正常 `apply`，再 `inspect`。
   讀回最終 lock：本例 `AGENTS.md` 摘要應等於核准值及當前實檔，其他 pins 仍符合審閱集合；
   用自訂檔案基準確認內容沒被安裝器改寫。不要直接改 lock、省略全部舊 pins，
   或盲目重算所有差異以求通過。

若審閱後檔案再變更，request 檢查或引擎的 `protected-input-conflict` 應停止；
lock／candidate／計畫變更也須處理衝突，重新審閱、plan，不沿用舊 plan hash。
安裝後的文件維護依[保護期間](#保護到何時)處理。此例未涵蓋所有跨版本或跨平台組合。

前面初裝教學的程式刻意在既有安裝時停止；不要只移除其保護判斷就拿去重裝。
Legacy v0.18／早期 RC 的移轉、跨電腦復原、全專案清除都不是這個更新範例
已驗證的行為。破壞性重裝必須另外閱讀
[本版 breaking reinstall 手冊](breaking-reinstall.md)，
選定精確 cleanup／preservation 與 Git baseline 後才執行。

### 唯讀核對升級摘要

將下列程式另存為 `summary.py`，在專案外另備一個證據目錄，放入同一次升級的原始
`before.lock`、`plan.json`（成功的完整回應）、`apply-request.json`、`apply.json`
與 `after.lock`。lock 必須按原始位元組複製，勿重新序列化。初裝沒有 before.lock。
使用已裝 PyYAML 的 Python 執行 `python -I -B summary.py <證據目錄>`。程式只讀取保存資料，
不重跑 apply。先以原引擎 inspect 核對受管內容並另存原始回應。

- `planned` 按 delta 的 action 列出預計路徑，另列專案編輯。僅在成功結果、計畫、
  根路徑及兩側 lock 能對上時，才從 `verified_pair` 讀出兩份 inventory 的內容差異、
  編輯後釘選及 lock 是否改變。它不能證明每筆系統呼叫或用戶端載入。
  刪除的專案檔沒有 after pin，須核對原 intent、實檔與操作紀錄。
  受管檔內容變更 95 筆加 1 筆專案改寫，可以解釋 `reported_counts.changed` 的 96；
  lock 另計，mode-only、僅描述變更及同內容編輯不能直接累加。若結果為 `unchanged`，
  應核對相同 lock。中斷、資料不符或目錄搬移未能配對時結果為 null，保留診斷與計數，
  依復原步驟處理。報告不驗證來源真偽，也不能代替正式驗收。
- `skills` 是選取的 ID。依 binding 分列各 adapter 入口、知識參照、角色與未知類別。
  同一技能可有兩個入口，另有參照檔。請按群組逐一核對目的地。
- 比較某選配時，另存兩側該技能的原始 skill-package.yaml 為 `before.yaml`、`after.yaml`，
  以及各自成功的 derive 回應 `before.derive.json`、`after.derive.json`。執行
  `python -I -B summary.py <證據目錄> requirement-author problem-frames-method`。
  `capability` 依前後順序列出狀態。`undeclared` → `not-selected` 是新宣告但未選，
  前後皆 `not-selected` 是持續未選，`available-at-derive` → `unavailable` 表示組裝時
  可用的資源現在缺少。需再比對同名宣告的 package、版本和 resources。資訊不足為
  `unknown`，必要相依失敗仍依原組裝診斷停止。程式不補裝、不推定執行期可用。

```python
import hashlib, json, sys
from pathlib import Path
import yaml

folder = Path(sys.argv[1])
def load(name):
    path = folder / name
    return json.loads(path.read_bytes()) if path.is_file() else {}

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def snapshot(side):
    path = folder / (side + ".lock")
    if not path.is_file():
        return {}, None
    raw = path.read_bytes()
    return json.loads(raw), digest(raw)

def projections(lock):
    if "desired" not in lock.get("selection", {}) or "files" not in lock.get("inventory", {}):
        return None
    groups = {}
    for row in lock["inventory"]["files"]:
        if row["kind"] != "runtime":
            continue
        binding = row.get("binding") or {}
        kind = "unknown"
        if {"skill", "adapter", "entry_name", "core_entrypoint", "template_sha256"} == set(binding):
            kind = "entry/" + binding["adapter"]
        elif set(binding) == {"skill", "knowledge", "member"}:
            kind = "knowledge-reference"
        elif "sub_agent" in binding:
            kind = "role"
        groups.setdefault(kind, []).append(row["destination"])
    return {"skills": lock["selection"]["desired"]["skills"], "runtime": groups}

def capability(side, lock, skill, use_id):
    if skill is None or "desired" not in lock.get("selection", {}):
        return "unknown"
    desired = lock["selection"]["desired"]
    if skill not in desired["skills"]:
        return "skill-not-selected"
    meta = folder / (side + ".yaml")
    target = ".ai/core/skills/" + skill + "/skill-package.yaml"
    hashes = {r["destination"]: r["sha256"] for r in lock["inventory"]["files"]}
    if not meta.is_file():
        return "unknown"
    raw = meta.read_bytes()
    if digest(raw) != hashes.get(target):
        return "unknown"
    uses = yaml.safe_load(raw).get("knowledge_consumption", [])
    use = next((r for r in uses if r["id"] == use_id), None)
    if use is None:
        return "undeclared"
    if use["requirement"] != "optional":
        return "required"
    if use["package"] not in desired["knowledge"]:
        return "not-selected"
    result = load(side + ".derive.json")
    if (result.get("identity") != lock["candidate_identity"] or
            result.get("outcome") != "assembled" or "unavailable" not in result):
        return "unknown"
    missing = any(r.get("package") == skill and r.get("consumption") == use_id
                  for r in result["unavailable"])
    return "unavailable" if missing else "available-at-derive"

before, old_hash = snapshot("before")
after, new_hash = snapshot("after")
preview, applied = load("plan.json"), load("apply.json")
plan = preview["plan"]
details = applied.get("details") or {}
outcome = applied.get("outcome")
canonical = (json.dumps(plan, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()
if preview["outcome"] != "planned" or preview["plan_sha256"] != digest(canonical):
    raise ValueError("check the saved plan")
approval = load("apply-request.json")
complete = (approval.get("operation") == "apply" and approval.get("expected_plan_sha256") == preview["plan_sha256"]
            and approval.get("project_root") == plan["project_root"]
            and applied.get("operation") == "apply" and outcome in {"applied", "unchanged"}
            and details.get("managed_state") == "managed-bytes-consistent"
            and old_hash == plan["expected_lock_sha256"] and new_hash is not None
            and new_hash == details.get("lock_sha256")
            and after["candidate_identity"] == plan["candidate_identity"]
            and after.get("project_inputs") == plan["project_inputs"]
            and after.get("operation_only", []) == plan.get("operation_only", [])
            and (outcome == "unchanged") == plan["noop"]
            and (not plan["noop"] or old_hash == new_hash))
changes = {}
for row in plan["delta"]:
    changes.setdefault(row["action"], []).append(row["destination"])
edits = [r["intent"] for r in plan["project_edits"]]
observed = None
if complete:
    def members(lock):
        return {r["destination"]: r["sha256"] for r in lock.get("inventory", {}).get("files", [])}
    left, right = members(before), members(after)
    pins = {r["path"]: r["sha256"] for r in after["project_inputs"]}
    edited = [e["path"] for e in edits if e["before_sha256"] != e["after_sha256"]
              and e["after_sha256"] is not None and pins.get(e["path"]) == e["after_sha256"]]
    observed = {"edited_and_pinned": edited, "added": sorted(right.keys() - left.keys()), "removed": sorted(left.keys() - right.keys()),
                "changed": sorted(k for k in left.keys() & right.keys() if left[k] != right[k]),
                "project_inputs": after["project_inputs"], "lock_changed": old_hash != new_hash}
skill, use_id = sys.argv[2:] or (None, None)
print(json.dumps({"planned": {"managed": changes, "project_edits": edits, "noop": plan["noop"]},
    "apply_outcome": outcome, "reported_counts": details.get("counts"), "verified_pair": observed,
    "diagnostics": applied.get("diagnostics", []), "before": projections(before),
    "after": projections(after) if complete else None,
    "capability": [capability("before", before, skill, use_id),
                   capability("after", after, skill, use_id) if complete else "unknown"]},
    ensure_ascii=False, indent=2))
```

### 發生失敗時

保留 operation/recovery 目錄、原 engine pin、request／response 與目前 lock；
不要刪除 `.ai/framework.operation` 或 `.ai/config-transition.operation` 來繞過狀態。
先 inspect。工具仍執行時應等待其完成；工具介面的 yield 不是安裝逾時或失敗。

確實需要 recover 時，依[復原手冊](recovery.md)選擇方向。本次升級若已將
`.ai/custom/` 更名為 `.ai/project/`，只能選 `finish`。請使用相同 API
共同欄位，加上 `operation_root`、原 operation 的 `operation_sha256`、
`direction`、目前 `expected_lock_sha256`、`expected_marker_sha256` 和真實
maintenance 宣告。雜湊必須來自保留輸出或實際 raw bytes，不能猜測。
`restore` 是該次 operation 的回復，不是一般舊版降版命令。
若 operation 資料遺失、內容漂移或仍有其他 writer，先交回復原 owner；
本手冊沒有以成功安裝推論 recovery 測試也成功。

完整欄位、`operation.json` raw hash 的取得方式及請求產生範例，見
[復原手冊](recovery.md)。

### 安裝後的使用驗收

確認 `.ai/core/skills/<id>/`、所選 knowledge、Codex 的 `.agents/skills/`
或 Claude 的 `.claude/skills/`，以及實際 lock selection 都符合計畫。
開啟使用該專案的 runtime，以一個手冊範例呼叫已裝 skill，核對它使用的
入口、版本、允許路徑與缺少知識的回報。runtime discovery 若尚未更新，
依該 runtime 的專案載入方式重新開啟／載入，不能把檔案存在當作已執行。

安裝 `ai-context-init` 後仍須另行呼叫 `initialize`；工具型 skills 的
project config 依[共通設定](tool-skills.md)準備。此框架不替你的應用程式
執行 build/test，也不自動採納來源庫的 GitHub、workflow 或授權政策。

## 8. 平台與常見問題

以下矩陣區分舊版 v0.19.0 行為與已發布 v0.20.0 的暫時 macOS 路徑；
平台列為支援不代表你的檔案系統、candidate 或 runtime 已完成驗收。

| 操作 | Windows | 64-bit Linux | macOS |
| --- | --- | --- | --- |
| `derive-subset` | 可組裝；依本機 mode materialization | 可組裝；依本機 mode materialization | Fable 回報可組裝；不代表可原生套用 |
| `inspect` | 唯讀檢查 | 唯讀檢查 | 可走唯讀檢查；不評估 runtime readiness |
| `plan`／`apply`／`recover` | 原生 backend；本機 NTFS／ReFS | 原生 backend；需 `renameat2` 與允許的檔案系統 | v0.19.0 拒絕；v0.20.0 接受 64-bit macOS，保證較弱，見下文 |
| breaking reinstall | 同樣受原生 backend 與 Git 前置條件限制 | 同樣受原生 backend 與 Git 前置條件限制 | v0.20.0 使用同一暫時後端，並保留 Git 前置條件 |

### v0.20.0 的暫時 macOS 路徑

依 2026-10-08 的 owner 決定，64-bit macOS 暫時使用 Python 標準函式庫後端。
使用對應的新 engine 與完整 pin，重新 derive POSIX candidate，並設定
`mode_policy: "posix-permissions"`、`failure_domain: "process-termination"`。
維護 request 的欄位沒有新增開關；此路徑會自動選用，plan、apply、recover
及 breaking reinstall 的結果會帶有 `macos-reduced-guarantees` 診斷。

仍保留 candidate／engine pins、檔案雜湊、link／路徑邊界、明確 project edits、
maintenance 宣告及參與 writer 的鎖定。既有目的檔案在未指定 replacement 時
仍會被拒絕，但「確認不存在 → rename」之間可能被其他 writer 插入變動；
這不提供原生的 atomic create-if-absent 保證。

檔案內容仍 flush、fsync 並讀回；目錄 flush 與檔案系統類型資格檢查則省略。
`process-termination` 在此只代表保留 journal 的盡力復原，不代表和 Windows／Linux
原生後端相同的保證。`project-volume-loss`、斷電與硬體故障不受支援。
使用時須實際停止所有受影響 session／tool／external writer；中斷或競爭寫入
可能需要人工核對。這個診斷不是互動式確認，也不等於 macOS 實機驗收通過。

此路徑已包含在 v0.20.0 的 engine；舊版 v0.19.0 的 engine 與 pin 維持原樣。

### Windows／Linux 原生後端與既有回饋

Windows backend 接受本機 fixed／RAM volume 的 NTFS／ReFS。Linux backend
檢查 ext-family（`0xef53`）、XFS、Btrfs、tmpfs、ramfs 的檔案系統識別，
並需要 `renameat2`；路徑、mode、掛載／link 與 durability 宣告仍須通過檢查。
網路分享、FUSE、overlayfs 不在這個允許集合。容器內的 project、candidate、
engine、scratch、staging、recovery 都須核對；named volume 的底層檔案系統
不一定符合條件。`process-termination` 宣告也不是斷電或 VM 消失後的保證。

Fable 在 macOS 主機搭配 Linux VM 的回饋，包含 XFS volume 上的操作及
將 Linux materialized files 複製回 macOS 後的 inspect；這是外部回饋，
本頁修訂沒有重跑原生安裝。複製時若改變 mode bits，可能造成 drift。
Git clone 的跨平台攜帶、runtime 自動 discovery 和各工具型 skill 的平台
支援都須分別驗證，不能由 `managed-bytes-consistent` 推論全部可用。

### 常見問題

| 情況 | 處理方式 |
| --- | --- |
| `layout-migration-pending` | 獨立目錄搬移尚未完成。保留原計畫，先核對原操作的續作條件 |
| `layout-receipt-conflict` | 保留兩份收據、lock 與協調檔，依 `path`、`reason`、`next_action` [查明衝突再重跑 `inspect` 和 `plan`](recovery.md#規劃時遇到舊目錄搬移收據)。搬家後即使雜湊一致，原計畫的根目錄也可能不符。 |
| `invalid-json` | selection/request 使用無 BOM 的 UTF-8 JSON；不傳 YAML、重複 key 或未知欄位 |
| `project-input-omitted` | 成功 plan 的非阻擋提醒：審閱該 path 的舊 pin 是否刻意撤銷；要保留則補入 protected input 或允許的 project edit 後重新 plan |
| `dependency-closure` | 依下載 catalog 補齊必要依賴；`.NET` 要明列 common |
| `path-budget` | 依診斷指定的根角色與實測量調整，重新 plan；recover 保留原身分與路徑，依[預算指引](path-budgets.md)處理，不放寬限制 |
| `path-limit` | 修正選取的相對 member／layout；縮短根無法解決相對長度或深度限制 |
| `native-platform` | 核對 engine 版本與平台；v0.19.0 的 macOS 維護仍不支援，v0.20.0 需 64-bit macOS |
| `macos-reduced-guarantees` | v0.20.0 的暫時 macOS 路徑；先停止所有 writer，保留復原紀錄並依上文解讀較弱保證 |
| 不支援的 filesystem／volume | 核對每個 root 的實際掛載與檔案系統；保留證據後選支援的本機位置 |
| managed drift／conflict | 比較原 lock 擁有的 bytes 和目前客製變動，再由 owner 決定保留方式 |
| recovery-needed | 保留 marker 與 operation，走精確復原流程，先停止受影響能力 |
| 已裝知識但沒有專門規範覆蓋 | 核對 resource、bindings、authority hash 與 task selector；存在不等於採用 |
| 找不到 `ai-context-init` | 舊 `complete` 不含它；另選該 skill／initialization preset |
| 工具讀不到 Python 套件 | 確認 `-I` 使用的同一個 interpreter/venv；user site 或 PYTHONPATH 不會補依賴 |

Windows 使用 `mode_policy: windows-inventory-only`。Linux 與 v0.20.0 macOS 要求
`posix-permissions`；需在目標平台重新 derive candidate，使 build 的 mode
materialization 與該平台相符，不能直接把 Windows subset 當成 Linux 安裝驗收。
Linux／macOS 可將相應版本的 JSON request 透過 stdin 交給
`python -I -B /absolute/engine/src/tools/maintain_framework.py < request.json`，
並使用該平台的絕對本機路徑。Windows 教學範例本身不構成 Linux／macOS
安裝、檔案系統 durability 或跨平台還原的驗收證據；各平台須另行驗證。

診斷中的 `Keep affected capabilities inactive` 是要求保持受影響能力停止，
不是 runtime 已停用的探測結果。`original`／`prefixed` 則只控制 runtime
skill 名稱是否加 `aicf-` 前綴，不控制能力啟用與否；是否真正停止活動或
成功呼叫 skill，仍需實際核對。

## 9. 驗收範圍與限制

以實際所選 source、catalog、engine、candidate、lock 與保留的操作結果判定
這次安裝。舊版或不同 candidate 的測試不能自動證明本次成功。先以隔離目標
驗證所選情境，再依授權操作實際專案。

檔案完整、初始化文件、新對話中的 skill 行為、recover、breaking reinstall、
知識語意採納及 hosted／產品執行是不同證據。只執行了其中一項就只回報那一項；
未執行、受環境限制或需要其他 owner 決策的部分保持明確。

安裝 init 後，請依 [init 手冊](skills/ai-context-init.md) 另行建立協作起點；
初始化產出的專案文件不歸 managed skill 所有，更新／移除套件不重設團隊規則。

## 升版後的協作入口對齊

若要實際檢查與精簡現有規則，請參考[升級後的操作範例](context-maintenance.md)。

已安裝且一致的 `inspect`，以及成功 `apply`（包括 `unchanged`）會在
`details.context_follow_up` 回報 `status: review-needed` 與
`semantic_assessment: not-performed`。這是後續工作提示，並未檢查根目錄
規則或確認語意 drift；`project_readiness` 仍為 `not-assessed`。未安裝、
drift、失敗及 recovery-needed 不提供安裝完成的交接，先依原診斷處理。
這是 API 2 details 的新增欄位；舊 engine 沒有它時，仍可依下列流程檢視。

同樣的檢查與成功套用結果，以及既有安裝的成功 `plan`，還會在
`details.sub_agent_policy` 提示模型政策的狀態。即使安裝是 `unchanged`，
仍可能需要更新選型。若為 `different`，請依[升級既有模型政策](sub-agent-management.md#升級既有模型政策)
預覽差異。提示不進入安裝計畫或雜湊，不會自動套用模型、變動原生設定或授權 premium。
舊引擎沒有此欄位時，可用模型管理工具另行檢視。

原地更新與預覽交付採以下順序：

1. 完成安裝讀回，記錄 managed state；保留規則及自訂檔案的安裝前後證據。
2. 檢視現有協作入口與索引，以及實際 installation selection、configuration、
   model policy 和已選用 registry。即使本次 managed bytes 全部未變，仍可能
   存在較早留下的入口落差。已有且仍適用的維護結果可以沿用。
3. 使用已選定的 `ai-context-init refresh` 或目標事實維護方法，更新事實與
   導覽。不要因 template hash 不同就宣告專案政策錯誤。
4. 將需要改變條文的差異交給專案維護 owner；可使用既有 governance
   `propose/apply`。已明確授權的有界維護不必重跑 proposal。保留刻意的
   客製差異，缺少採納決策時列為未解決，不自動裝入另一個 skill。
5. 分別回報安裝一致性、事實刷新、政策對齊及未解決事項。安裝階段的
   「project bytes 保留」不應成為後續已授權文件維護的永久禁止條件。

例如可以向 Agent 指定：「依目前實際安裝與已採納的模型政策，刷新既有
AGENTS 與索引導覽；有明確政策依據的過時委派條文，以有界治理修改對齊。
保留其他團隊規則，回報未解決的採納差異及實際讀回結果。」這個範例是
指令型操作，沒有同名 refresh CLI；應選用實際可用入口與目標寫入權限。

提示每次符合條件的讀回都可出現，因 installer 不保存 context 完成狀態。
不需要建立第二份採納 ledger。根目錄可透過已審閱的精確 project edits
處理；`.dev/INDEX.md` 等其他專案文件由一般授權文件維護處理，無須擴大
installer allowlist。兩者不構成跨文件原子交易，也不證明 runtime 已遵循政策。

## 改用 code-implementer

目前來源的 [code-implementer](skills/code-implementer.md) 保留 `implement` 操作。
`collaboration`、`complete`、`engineering`、`source-repository` 四個來源 preset 已改用新入口。
舊成品和已安裝入口依各自版本運作。新 catalog 沒有舊 ID 的別名。
若沿用 preset，請先看[從舊 preset 升級](#從舊-preset-升級)。這次 `collaboration`、
`complete` 從 `0.4.0` 更新至 `0.5.0`，`engineering`、`source-repository` 從
`0.3.0` 更新至 `0.4.0`。實際版本以目標 catalog 為準。

| 既有 skills | 新選擇 | 需核對的限制 |
| --- | --- | --- |
| 只有 `local-change-implementer` | `code-implementer` 一次 | 保留局部修改限制與 `local-change` 綁定。 |
| 只有 `slice-implementer` | `code-implementer` 一次 | 保留原有行為範圍與 `implementation` 綁定。 |
| 兩者都有 | 合併為一個 `code-implementer` | 保留兩種 capability 的篩選條件與權限，分開比對。 |
| 都沒選 | 維持未選 | 不因新版預設組合而自行加入。 |

1. 核對專案入口、腳本和自訂設定引用。先依[測試資源的綁定遷移](#測試資源的綁定遷移)處理改由 `testing` 提供的資源，保留其他選配、綁定 ID、資源、操作、路徑、技術條件與權威來源。原本限制只能局部修改的專案，應在專案規則中保留限制。單一入口能處理兩種工作，安裝本身不會替專案限制編輯範圍。
2. 依本頁的安裝流程使用新版 catalog 重新組裝候選子集。`testing` 與 `rust` 都需明選。比對未提供的資源、版本及相依性。若選了 `dotnet`，也要保留相符的 `engineering-common`。
3. 先檢查 plan，核對舊託管入口的移除與新入口的新增，含原先採用的前綴和平台。保留自訂項目。若出現 `unowned-collision`，代表目的地有未受舊安裝管理的檔案，即使內容相同也會衝突。遇到漂移或衝突時，先釐清歸屬，避免直接覆寫、搬移或刪除。
4. 只套用已核對且獲准的計畫，確認實際入口、選配與讀取範圍。由引擎產生 lock。歷史測試與決策仍保留當時的技能名稱。

若自訂報表讀取 `unavailable`，請把 `package` 的技能 ID 改為 `code-implementer`。
`consumption` 保留局部的 `common-local-change`、`dotnet-local-change` 及協調的
`common-implementation`、`dotnet-implementation`。測試包則分別使用 `testing-local-change` 與
`testing-implementation`。同一個入口可能同時列出兩組缺少的資源。
請依本次範圍判讀，不能用另一組補上缺口。專案自訂的 binding ID 及 selector 仍照原來的限制使用。

## 測試資源的綁定遷移

升級至 `engineering-common@0.5.0` 時，先比對舊 selection 中的 `package` 和 `resources`。
下表三個資源 ID 都保留。實際讀取位置依新版安裝索引的 `member`，不能把 ID 去掉
`member:` 前綴當成檔案路徑。未升級的專案繼續依原本的 catalog、lock 和安裝內容運作。

| 原先在 `engineering-common` 的資源 ID | 新套件 | 套件內的檔案 |
| --- | --- | --- |
| `member:references/GWT-TEST-HANDOFF-CONTRACT.md` | `engineering-common` | [bdd/gwt-test-handoff.md](../src/knowledge/engineering-common/bdd/gwt-test-handoff.md) |
| `member:references/TEST-DESIGN-HANDOFF-CONTRACT.md` | `testing` | [references/TEST-DESIGN-HANDOFF-CONTRACT.md](../src/knowledge/testing/references/TEST-DESIGN-HANDOFF-CONTRACT.md) |
| `member:references/mutation-testing.md` | `testing` | [references/mutation-testing.md](../src/knowledge/testing/references/mutation-testing.md) |

- **只用 GWT 或 .NET 工具的專案**可以沿用原綁定。更新寫死的 GWT 路徑。`dotnet` 仍需
  `engineering-common`，其 `member:testing/mutation-testing.md` 仍提供 Stryker.NET 指引。
- **整筆綁定都移到 Testing 時**，在 `knowledge` 明選 `testing`，把該筆 `package` 改成 `testing`，
  保留綁定 ID 和原有限制。
- **一筆綁定涵蓋兩個套件時**，明選兩包並拆成兩筆。原 ID 留給共通包的資源。
  為移出的資源指定未使用的綁定 ID，保留原來的 `selector`、`authorities`、`use_as` 和
  `required_for_coverage`。這三項資源都是參考知識，`required_rule_ids` 維持空陣列。

其他綁定保持原樣。綁定依 ID 排序，資源清單也要排序且不重複。
未使用移出資源的專案不用為了升級加裝 `testing`。

例如原本 `access-design` 包含表中三個資源，只供 `tests/access` 下的設計工作使用。
以下是選用兩包後的 `bindings` 陣列範例。此例原本沒有 authority，實際專案須保留自己的設定。

```json
[
  {
    "id": "access-design",
    "package": "engineering-common",
    "resources": ["member:references/GWT-TEST-HANDOFF-CONTRACT.md"],
    "use_as": "knowledge",
    "selector": {
      "capabilities": ["test-design"], "operations": ["design"],
      "path_prefixes": ["tests/access"], "technology_profile": null,
      "file_types": ["md"], "execution_modes": ["direct"]
    },
    "authorities": [], "required_rule_ids": [], "required_for_coverage": true
  },
  {
    "id": "access-design-testing",
    "package": "testing",
    "resources": [
      "member:references/TEST-DESIGN-HANDOFF-CONTRACT.md",
      "member:references/mutation-testing.md"
    ],
    "use_as": "knowledge",
    "selector": {
      "capabilities": ["test-design"], "operations": ["design"],
      "path_prefixes": ["tests/access"], "technology_profile": null,
      "file_types": ["md"], "execution_modes": ["direct"]
    },
    "authorities": [], "required_rule_ids": [], "required_for_coverage": true
  }
]
```

一般交接適用於 `test-design` 的 `design`／`review`、`review` 的 `review` 和
`implementation` 的 `implement`。變異測試另可用於 `local-change` 的 `implement`。
兩者都需要適用的已存綁定，安裝導覽不會授權讀取。若舊 selector 超出新資源的適用範圍，
或原本要求的覆蓋無法保留，先由專案負責人決定如何收斂。不要刪除必要條件或把局部修改改成協調實作。

保留舊的套件歸屬會讓 derive 以 `binding-unresolved` 拒絕，單獨加裝 `testing` 也無法修正。
使用[既有升級流程](#既有-managed-安裝的調整)重新組裝，核對 saved selection、catalog pins 和計畫中的
舊託管檔移除、新託管檔新增及自訂檔案保護。完成後依新版 lock 讀回實際成員路徑與綁定，
確認重新規劃沒有額外變更。歷史驗收證據保留原來的版本與路徑。

### 選用 BDD 自動化與範例

原有的 GWT 步驟交接綁定可以保留。要讓 Skill 讀取其他資源時，請在 `engineering-common`
明確綁定所需的 ID，並核對實際任務的條件。只需交接時，無須新增下列資源。

| 資源 | 能力與操作 |
| --- | --- |
| `member:bdd/automation.md` | `test-design` 的 `design` 或 `review`、`implementation` 的 `implement`，或 `review` 的 `review` |
| `member:bdd/examples/library-renewal.feature`、`member:bdd/examples/transactional-message.feature` | `test-design` 的 `design` 或 `review`，按需以 `use_as: example` 選擇各檔 |

例如 `test-design` 的 `review` 能讀到自動化指引時，程式審查仍需符合 `review` 能力的綁定。
限定在 `tests/access` 的綁定也不能用於其他路徑。請保留舊綁定的條件，避免為了讓另一個角色
讀到同一份指引而放寬範圍。局部修改不取用協調實作的資源。

## 新 test-designer ID 的受控升級

目前 source catalog 使用 canonical `test-designer`；新 catalog 不接受舊 `bdd-gwt-test-designer` ID，也沒有 alias engine。既有安裝不能只改名稱當作已升級。

1. 明確把 selection 的舊 ID 換成 `test-designer`，並核對所選 catalog 的 knowledge resource IDs。舊 BDD 文件已拆為主題文件，不能原封不動帶入引用它們的 bindings。
2. 依下表明確選擇替代資源；保留 binding ID、selector、authority、coverage 設定、未受影響的 bindings、其他 components 與專案 custom 內容，再依既有 derive 流程產生 subset，檢視 catalog 與選擇差異。
3. 以既有 plan 流程確認刪除舊 managed entry／新增新 entry 的計畫；確認沒有非預期變更。
4. 僅 apply 該精確 plan。若有 managed drift 或 custom collision，停在原本衝突處理流程；不得自動刪除或改名 custom 內容。

| 舊 resource ID | 新 catalog 的選擇 |
| --- | --- |
| `member:references/BDD-METHOD.md` | 依原用途選 `member:bdd/discovery.md`、`member:bdd/formulation.md`、`member:bdd/automation.md`；需要導覽時另選 `member:bdd/README.md` |
| `member:references/GHERKIN-SCENARIOS.md` | `member:bdd/gherkin.md` |
| `member:references/GWT-TEST-HANDOFF-CONTRACT.md` | ID 與套件保持不變，檔案移入 `bdd/`。一般測試交接改由 `testing` 提供，詳見[綁定遷移](#測試資源的綁定遷移)。 |

這是由升級者檢視的資源對應，不是自動 alias 或隱含擴大允許讀取的範圍。只有套件宣告和 binding 同時允許、且符合本次任務的文件才可消費；不得以來源倉庫檔案補足缺少的安裝資源。

Prefixed entry 為 `aicf-test-designer`，canonical package ID 仍為 `test-designer`，prefix 不建立另一個 ID。這是來源能力的升級說明，不代表已執行安裝或遷移。

保留的 legacy target-authority 標記屬其選定歷史 target，不是新 catalog 的 alias 或現行 runtime route；本次未遷移 legacy authority。既有 spec／Test Spec／測試證據保留原 ID、版本與來源，歷史引用不須為了退役 ID 全面改寫；只調和目前有效的選擇、入口和規範 owner。

## 領域／軟體架構 skill 退役與升級

本版 catalog 不再提供 ddd-ca-hex-architect，且沒有 alias；明選 domain-model-designer、
software-architect 或兩者，再依本頁既有 inspect/plan/apply 流程與授權升級。
domain-model-designer 負責領域探索／建模，software-architect 負責軟體架構；原來需要兩者的選擇應明列兩者，不能把其中一個當成舊 skill 的 alias。保留專案規格與歷史決策紀錄，不以套件退役刪除它們。
詳細 selection、bindings、managed drift 與既有 installed snapshot 的區別見
[遷移指南](skills/domain-architecture-migration.md)。來源修改不自動改寫本專案的安裝。


### local-backlog 退役與 Issue 操作選擇

目前來源已移除獨立 `local-backlog` 套件。升級選擇須移除該 ID，然後依本頁
inspect／plan／apply 流程審閱並移除其 managed core 與 runtime entries。
專案既有 work-item records、客製設定和未知檔案不得因此刪除；套件移除不等於資料遷移。
保留原 lock、舊 engine 和 recovery 資料，依實際 plan 處理 managed drift。

目前來源的 `software-development-orchestrator@0.5.7` 提供空白／實驗性 issue-control／project
自有 route 三種[設定](skills/software-development-orchestrator.md)。新的 issue-control
skill 尚未提供，不會預設安裝；選取不可用 route 會明確停止。需要既有本機 backlog
工具的專案應在升級前安排其資料及操作承接，不能假設新 skill 已可替代。

### 實驗性 Workflow Board 選配

`complete` 是來源列出的 16-skill preset，不是 catalog 全選。
離線工作可單獨明確選取 `workflow-records@0.2.0`；需要 Board bridges 時再明確
選取 `workflow-board-experimental@0.1.0`（required dependency 為前者），
以正常 derive／inspect／plan／apply 流程檢查選擇與移除。安裝不等於啟用；實驗性
CLI 每次須明確 `--activate`。升級不根據既有 binding 自動新增套件，也不改寫
production DB 或設定。參閱[模組圖與相容性](workflow-module-map.md)。

Problem Frames 方法可明選 `"knowledge": ["problem-frames"]`，不需選 skills。
一般預設、common-only 及 CBF-author-only 不會帶入；讀取路徑、binding 範例
與普通／正式 CBF 工作的界線見[方法選配](knowledge-packages.md#明選-problem-frames-方法)。

### Skill 入口的版本指引

來源 Codex／Claude adapter `0.2.0` 依 skill 的實際 metadata 產生入口：版本 1／2
沿用工具介面，版本 3 起依 `execution` 選擇指令或工具；版本 4／5 僅在宣告
`knowledge_consumption` 時顯示知識選配指引，版本 5 僅在工具宣告 `support_files`
時顯示執行資源完整性要求。各版本的 runtime requirement 仍按 `for_operations`
生效。這是入口呈現更新，既有 metadata 的操作語意維持原樣。

Engine protocol 仍為 `2.0.0`，實際工具來源由 `source_commit` 與逐檔雜湊固定；
adapter 版本、模板識別與 skill metadata 版本各有其契約。受支援的歷史模板依原始
雜湊重建原始產物，舊 Codex 入口路由也繼續保留。新來源不會改寫既有安裝；
使用時依所選發布成品核對版本、pin 與 lock。
