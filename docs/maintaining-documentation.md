# 維護產品文件

`docs` 說明 framework 成品的安裝、選擇、使用方式、輸出與限制。
`src` 擁有產品會提供的 skill、知識、role、template、schema 及工具；
`.dev` 保留此來源專案的規範、紀錄與協作流程。

本專案同時開發及使用 framework，來源與安裝副本重複出現是正常情況。
先修改 `src` 與套件宣告，成品準備好後才依另行選定的安裝／升級流程
更新 `.ai/core` 和 runtime entries。直接修改安裝副本會產生漂移。

## 專案格式設定

根目錄 `.editorconfig` 由各專案團隊維護，包含縮排、換行、行長、命名與
程式碼風格等選擇。本來源庫的 `.editorconfig` 只供本專案開發使用，
不作為 framework 預設配送或升級覆寫的檔案；使用端沿用自己的設定。

若某項能力需要特定設定，framework 可在 `src` 提供最小參考片段與用途說明，
由使用端審閱後自行採用。例如 .NET 知識包的
[Analyzer severity 片段](../src/knowledge/dotnet/tooling/on-demand-mechanical-validation/recipes/analyzer-severity.editorconfig.snippet)
只提供診斷嚴重度參考，不代表已採用或啟用，也不取代團隊的完整 `.editorconfig`。
使用端採用後的設定由使用端維護，安裝知識包本身不會寫入其根目錄設定。

## 撰寫使用說明

從使用者的任務開始，說明用途、適用情境、所需輸入、操作、輸出與限制。
提供可直接改寫的 prompt 範例；依情境選擇數量，不強制每份文件套用相同模板。
指南引用產品來源或固定發行版本，避免完整複製 agent 的執行契約。
人類指南是說明；實際 skill 指令與 metadata 仍由產品來源及安裝版本擁有。

保留文件的版本基準。尚未發布的來源能力應標明來源分支範圍，不得當成
已下載 ZIP 的內容。安裝、規則採用、執行、測試、合併及發布各有自己的證據。

## Skill 選讀表與演進

[Skill 目錄](skills/README.md)是現行來源能力的人類選讀入口，彙整版本、主要責任、
邊界與操作形式；`docs/skills/<skill-id>.md` 補充輸入、輸出、範例與限制。
來源的 `SKILL.md`、operation references 與 package metadata 擁有實際能力契約，
此表不建立第二套路由或批准規則。

Skill 新增、拆分、改名、退役或職責改變時，同一產品變更也更新選讀表與受影響的
單項說明、常見選擇、知識覆蓋及安裝／遷移導航。檢查來源 ID、版本、操作、可選性
與描述一致；未實作的提案留在規劃文件，不提前列成可用能力。
一般入口以連結到本表為主，避免重複維護 skill 總數；固定發行指南保留原版本事實。

[職責變遷文件](../.dev/guides/ai-collaboration-guides/SKILL-RESPONSIBILITY-CHANGES.md)
保存歷史比較、原因與承接狀態；新交付可新增有來源的變更紀錄，不能重寫既有固定比較
來冒充目前狀態。文件核對是相應交付的一部分，不另建立維護平台或每次必跑的產品測試。

## 同步 Skill 入口繁中譯本

[技能目錄](skills/README.md)按發行清單提供三個入口。使用說明以任務為主，
繁中譯本逐段對應英文 `SKILL.md` 的名稱、描述與正文，保留操作識別碼、命令及原套件連結。
譯本只供閱讀，不隨套件安裝。執行指令仍以對應版本的英文原文為準。

1. 修改技能時，對照英文差異更新 `docs/skills/translations/<skill-id>.md`。
   保留段落、清單及小標題順序。逐條核對「必須」、「不得」、「可選」、例外、授權和停止條件。
   參考文件、工具及範本只連回來源。若它們另有變更，仍要核對使用說明是否適用。
2. 核對套件版本與目錄。新增、改名或移除技能時，一併調整使用說明、譯本、
   目錄連結與 DocFX 導覽。手冊各頁的連結必須指向同一技能。
3. 從儲存庫根目錄執行下列唯讀檢查。原文只要有變動，即使版本未變，
   檢查也會列出新的來源摘要。確認譯文語意後，才將對應頁的
   `source-sha256` 註解換成檢查輸出的完整註解，再執行一次。

```sh
python -I -B docs/.docfx/check_translations.py
```

摘要涵蓋完整英文入口（含檔頭，換行統一為 LF 後以 UTF-8 計算 SHA-256）。
Documentation 工作流程會在手冊、發行清單、技能入口或套件中繼資料異動時執行檢查。
檢查失敗會中止該次網站建置。摘要與結構相符只能證明來源和文件形式對得上，
審查者仍須比對譯文是否保留原意，尤其不能只更新摘要就視為翻譯完成。

## 整理與引用

可重用方法應放入 `src` 的所屬 component，宣告成員及跨套件相依，
再由文件提供導航。產品資源可以要求 caller-selected 的專案事實，
但不應要求 framework 作者專案的特定 `.dev` 政策或私有紀錄。
Git revision 與舊路徑可作為歷史來源證據，不是安裝時必須存在的資源。

移除過時且無獨立經驗價值的操作說明；保留有用的決策理由及相容性責任。
此輪整理保留 `.dev/design`、`.dev/assessments`、`.dev/requirement`、
`.dev/adr`、`.dev/workflows` 的既有內容。它們的舊引用代表歷史狀態，
不應批次改寫成目前操作說明。

修改後檢查 current 文件引用、套件 closure 與受影響的 source checks。
內容檢查不能代替 runtime、native、hosted 或發布驗收。

正式版本 tag 前，依[來源發布政策](../.dev/standards/AI-CONTEXT-SOURCE-RELEASE-POLICY.md)
核對該版 source 與 `docs/` 的 skill 清單、操作及設定、安裝／移除、架構與資料流、
相容性和限制。仍有落差時先修正文檔，再交付 tag；合併 main 或標記預計版號
不等於已完成這項核對，也不代表發布。

## 從 Markdown 更新線上手冊

修改 `docs/` 或 `.github/workflows/documentation.yml` 後，送往 `main` 的 PR
會執行 [Documentation](https://github.com/YuChia-Wei/ai-collaboration-framework/actions/workflows/documentation.yml)
建置。先看 **Build and check the manual**，依錯誤訊息修正目錄、連結、段落錨點或搜尋索引。
PR 的建置不會改動[線上網站](https://yuchia-wei.github.io/ai-collaboration-framework/)。

合併後，工作流程從 `main` 重新建置。驗證成功才會將該次的靜態檔案直接交給
GitHub Pages，省去提交 HTML、建立 tag 或發布套件的步驟。網站只包含手冊與網站資源。
連到 `src/` 等位置的連結仍在 GitHub 開啟。

需要重新部署時，在 **Actions → Documentation → Run workflow** 選取 `main`。
確認 **Publish to GitHub Pages** 成功後，從該次執行的網站連結開啟修改過的頁面，
再用搜尋確認能找到新內容。若建置失敗，前一版網站會繼續提供服務。

## 在本機預覽產品網站

網站直接使用 Git 追蹤的 `docs/` Markdown 手冊。修改現有頁面後即可建置。
新增頁面時，先用 `git add` 納入新檔，並在 `docs/.docfx/guide.yml` 加入對應項目。
目錄中以 `index.md` 代表同層的 `README.md`。首頁文案在 `docs/.docfx/landing.html`。

準備 Git、Python 3.11 以上版本與 .NET SDK。在儲存庫根目錄開啟 PowerShell，
指定儲存庫外的工作目錄。第一次使用時安裝 DocFX 2.81.0。

```powershell
$Work = Read-Host '請輸入工作目錄的完整路徑'
dotnet tool install docfx --tool-path "$Work\tools" --version 2.81.0
```

每次建置使用新的輸出目錄。建置程式會在暫存副本中轉換連結，檢查目錄是否涵蓋所有手冊，
並驗證網站內的頁面、資源與段落連結。指向儲存庫原始檔的連結會開啟 GitHub 的 `main` 分支。

```powershell
$Preview = Join-Path $Work ("preview-" + [guid]::NewGuid())
python -I -B docs/.docfx/build.py --docfx "$Work\tools\docfx.exe" --output "$Preview\ai-collaboration-framework"
if ($LASTEXITCODE -eq 0) {
    python -I -B -m http.server 4173 --bind 127.0.0.1 --directory $Preview
}
```

開啟 `http://127.0.0.1:4173/ai-collaboration-framework/`，試著搜尋「升級」，
再從技能目錄開啟單項說明。按 `Ctrl+C` 停止預覽。
