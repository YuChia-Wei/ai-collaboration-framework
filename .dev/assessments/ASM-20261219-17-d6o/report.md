# 下游專案如何選用 Skill 與開發知識

ASM-20261219-17-d6o · 草稿 · 受評版本為 `main` 的 `9c18e35505aac5beb4c369be0797d175a36e57d9`。這份評估只記錄觀察與待驗證建議，未變更產品或專案規則。

## 先看一次實作任務

若使用者要在舊版 C# 專案改善集合配置，第一個可確定的問題是哪些檔案、專案與編譯條件受影響。第二個問題是目前操作能否讀到需要的知識。只有知道輸出筆數是否容易取得、篩選比例與集合生命週期，才適合討論預留容量。這三個判斷需要不同證據。

**建議先測現有資料能否把候選縮到有用的範圍。** 保留 repo 內的文件與既有 Skill，分別比較文件、衍生索引與唯讀查詢。額外的安裝粒度、宿主整合與自建執行環境各有獨立的採用條件。

## 固定版本的盤點

以 [manifest](../../../src/distribution/manifest.yaml) v2 為準。透過 `git ls-files` 列舉 `src/skills/*/skill-package.yaml`、`src/profiles/*.yaml`、`src/knowledge/*/content-package.yaml`，以 PyYAML 讀取並與 manifest 的 kind 和 ID 交叉核對。24 份 Skill metadata 中有 23 個列入 manifest，差額為 `standards-promotion`。另有 6 個子代理角色、3 個知識套件、Codex 與 Claude 兩種 adapter。這些數量不代表實際安裝或啟用。

11 個 preset 的 knowledge 都是空陣列。`knowledge` 只選 ADR 和 Lesson，`complete` 選 16 個 Skill。[本庫的選擇檔](../../../.ai/project/installation.json) 列出 16 個 Skill、兩個 adapter、零知識包與零 binding。它指向 0.25.1 的 catalog，不能拿來證明下游狀態。[安裝說明](../../../docs/knowledge-packages.md) 也區分選配、讀取、規範採用。

在 23 個 Skill 中，9 個有非空 `knowledge_consumption`，共 20 列，均為選配且缺失時該覆蓋不可用。按套件 ID 與版本比對，對每包計算列名資源 ID 聯集並核對資源表。各包消費者有重疊。

| 來源套件 | 成員檔 | 資源 | 有列名的 Skill | 聯集中的資源 |
| --- | ---: | ---: | ---: | ---: |
| dotnet 0.3.15 | 60 | 59 | 6 | 24 |
| engineering-common 0.4.6 | 38 | 37 | 9 | 26 |
| problem-frames 0.1.0 | 5 | 4 | 2 | 3 |

這是靜態上限。未列名的資源仍可能供直接查閱或其他用途。各列對應的資源 ID 都能在相符版本找到。沒有以此推定某次任務實際讀取或正確使用。

### F01　高優先，知識包目錄與特定操作能讀的內容有差距

[.NET 入口](../../../src/knowledge/dotnet/README.md) 引用的 `core/technology-selection.md` 提醒先查 SDK、框架與語言設定，但六個消費者均未直接列名此 ID。`core/csharp-conventions.md` 僅見於 [code-reviewer](../../../src/skills/code-reviewer/skill-package.yaml)。局部與切片實作分別列 11 與 13 個 .NET 資源，審查列 18 個。新增一篇知識即使可以搜尋到，也可能根本不在操作範圍。這個差異可由 metadata 直接證實，是否有意留給直接閱讀仍需看使用目的。先用這兩個 ID 做反例，避免把「找到」算成「可讀」。

### F02　高優先，已能驗證檔案，仍要判斷適用性

[選配與讀取](../../../src/distribution/catalog.py) 的 `resolve_selection` 核對 catalog、選項、依賴閉包及引用。[content.py](../../../src/distribution/content.py) 檢查資源種類、操作、能力、技術設定與規則 ID。`dotnet` 必須同選 `engineering-common@0.4.6`。安裝單位是套件，binding 可限用資源，沒有因此裁掉同包其他成員。

`read_installed_resources` 要求外部觀察的 lock 摘要、lock v2、管理檔與必要的專案輸入。單一資源查詢先收齊該資源**所有**綁定的權威來源，再比對語意條件。不能先挑有利的一筆。全索引需要全部綁定來源。來源摘要相符僅證明位元組相符，語意仍由目標專案判斷。讀取失敗時不得取用同次的部分結果或回到來源庫代讀。

[Selector 與 Resource](../../../src/distribution/schemas/contracts.schema.json) 有能力、操作和技術設定，Selector 另有路徑前綴、檔案類型與執行模式，並無專用的有效語言版本、目標框架或預覽功能欄位。59 個 .NET 資源中 54 個列相同的 13 個操作，單靠操作名稱無法精選。先測明確條件交集，技術版本另外提供可核對的情境，避免把專案未知當成適用。

### F03　中優先，已指定的 Skill 可以核實，仍須理解任務

[專案註冊表](../../../src/distribution/skill_registry.py) 的 `route-resolve` 依已存的 purpose 與 adapter 檢查專案或框架入口、投影及成員。成功仍將啟用及行為驗收標為未知。這個工具需要已指定的目的。它無法由專案數決定業務責任，也無權取代使用者指定的工作範圍。

## 查核界線與待續

已核對上述追蹤檔、安裝選擇與引用規則。沒有安裝下游、執行產品測試、呼叫外部模型或量測成效。下一步比對歷史更正、技術條件與查詢成本，整理可供獨立評估的情境。
