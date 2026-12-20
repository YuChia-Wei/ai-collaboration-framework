# 下游專案如何選用 Skill 與開發知識

ASM-20261219-17-d6o · 評估定稿 · 受評版本為 `main` 的 `9c18e35505aac5beb4c369be0797d175a36e57d9`。這份評估只記錄觀察與待驗證建議，未變更產品或專案規則。

## 先看一次實作任務

若使用者要在舊版 C# 專案改善集合配置，第一個可確定的問題是哪些檔案、專案與編譯條件受影響。第二個問題是目前操作能否讀到需要的知識。只有知道輸出筆數是否容易取得、篩選比例與集合生命週期，才適合討論預留容量。這三個判斷需要不同證據。

**建議先測現有資料能否把候選縮到有用的範圍。** 保留 repo 內的文件與既有 Skill，分別比較文件、衍生索引與唯讀查詢。目前沒有足夠依據要求每個任務都經過 Router，或由 AICF 接管模型執行。詳見[選型情境與評估觀察](evidence/cases.md)。

## 固定版本的盤點

以 [manifest](../../../src/distribution/manifest.yaml) v2 為準。透過 `git ls-files` 列舉 `src/skills/*/skill-package.yaml`、`src/profiles/*.yaml`、`src/knowledge/*/content-package.yaml`，以 PyYAML 讀取並與 manifest 的 kind 和 ID 交叉核對。24 份 Skill metadata 中有 23 個列入 manifest，差額為 `standards-promotion`。另有 6 個子代理角色、3 個知識套件、Codex 與 Claude 兩種 adapter。這些數量不代表實際安裝或啟用。

11 個 preset 的 knowledge 都是空陣列。`knowledge` 只選 ADR 和 Lesson，`complete` 選 16 個 Skill。[本庫的選擇檔](../../../.ai/project/installation.json) 列出 16 個 Skill、兩個 adapter、零知識包與零 binding。它指向 0.25.1 的 catalog，不能拿來證明下游狀態。[安裝說明](../../../docs/knowledge-packages.md) 也區分選配、讀取、規範採用。

在 23 個 Skill 中，9 個有非空 `knowledge_consumption`，共 20 列，均為選配且缺失時該覆蓋不可用。按套件 ID 與版本比對，對每包計算列名資源 ID 聯集並核對資源表。各包消費者有重疊。

| 來源套件 | 成員檔 | 資源 | 有列名的 Skill | 聯集中的資源 |
| --- | ---: | ---: | ---: | ---: |
| dotnet 0.3.15 | 60 | 59 | 6 | 24 |
| engineering-common 0.4.6 | 38 | 37 | 9 | 26 |
| problem-frames 0.1.0 | 5 | 4 | 2 | 3 |

聯集只代表這些 Skill 明列的靜態範圍。未列名的資源仍可能供直接查閱或其他用途。各列對應的資源 ID 都能在相符版本找到。沒有以此推定某次任務實際讀取或正確使用。

### F01　高優先，知識包目錄與特定操作能讀的內容有差距

[.NET 入口](../../../src/knowledge/dotnet/README.md) 引用的 `core/technology-selection.md` 提醒先查 SDK、框架與語言設定，但六個消費者均未直接列名此 ID。`core/csharp-conventions.md` 僅見於 [code-reviewer](../../../src/skills/code-reviewer/skill-package.yaml)。局部與切片實作分別列 11 與 13 個 .NET 資源，審查列 18 個。新增一篇知識即使可以搜尋到，也可能根本不在操作範圍。這個差異可由 metadata 直接證實，是否有意留給直接閱讀仍需看使用目的。先用這兩個 ID 做反例，避免把「找到」算成「可讀」。

### F02　高優先，已能驗證檔案，仍要判斷適用性

[選配與讀取](../../../src/distribution/catalog.py) 的 `resolve_selection` 核對 catalog、選項、依賴閉包及引用。[content.py](../../../src/distribution/content.py) 檢查資源種類、操作、能力、技術設定與規則 ID。`dotnet` 必須同選 `engineering-common@0.4.6`。安裝單位是套件，binding 可限用資源，沒有因此裁掉同包其他成員。

`read_installed_resources` 要求外部觀察的 lock 摘要、lock v2、管理檔與必要的專案輸入。單一資源查詢先收齊該資源**所有**綁定的權威來源，再比對語意條件。不能先挑有利的一筆。全索引需要全部綁定來源。來源摘要相符僅證明位元組相符，語意仍由目標專案判斷。讀取失敗時不得取用同次的部分結果或回到來源庫代讀。

[Selector 與 Resource](../../../src/distribution/schemas/contracts.schema.json) 有能力、操作和技術設定，Selector 另有路徑前綴、檔案類型與執行模式，並無專用的有效語言版本、目標框架或預覽功能欄位。59 個 .NET 資源中 54 個列相同的 13 個操作，單靠操作名稱無法精選。先測明確條件交集，技術版本另外提供可核對的情境，避免把專案未知當成適用。

### F03　中優先，已指定的 Skill 可以核實，仍須理解任務

[專案註冊表](../../../src/distribution/skill_registry.py) 的 `route-resolve` 依已存的 purpose 與 adapter 檢查專案或框架入口、投影及成員。成功仍將啟用及行為驗收標為未知。這個工具需要已指定的目的。它無法由專案數決定業務責任，也無權取代使用者指定的工作範圍。

### F04　中優先，安裝時少放檔案和任務時少讀檔案有不同的代價

[.NET 套件宣告](../../../src/knowledge/dotnet/content-package.yaml) 有 289 筆 required 引用，276 筆指向本包，13 筆指向共通包。以每個目錄各做一次靜態試算。計入 target.package 為 dotnet、target.path 在該目錄內、from 在目錄外的引用列，不按來源文件去重。

| 假設整個略過 | 可少裝的成員 | 其他成員仍指向它的必要引用 |
| --- | ---: | ---: |
| `integration/messaging/` | 2 | 18 |
| `architecture/ddd-cqrs/` | 6 | 35 |
| `tooling/on-demand-mechanical-validation/` | 15 | 3 |

例如移除 messaging 會牽涉入口、規則目錄和測試標準。[引用驗證](../../../src/distribution/content.py) 會檢查必要目標和 Markdown 本機連結。上表只算引用列，沒有刪檔或執行安裝，也未計其他套件、Skill 或下游 binding 的遷移成本。若干擾來自搜尋，先量實際誤讀。若下游確實要求相關檔案不得出現，才比較獨立選配包與包內模組。前者可沿用套件選擇，但增加版本相依。後者需同時處理成員清單、入口、規則、導覽副本、lock、舊選擇重建與升級復原。只關閉導覽不能阻止全文搜尋。

## 哪些條件可以交給程式

| 時機 | 可以核對的事 | 剩下的判斷 |
| --- | --- | --- |
| 安裝或更新 | [derive-subset](../../../src/tools/derive-subset.py) 依明選 preset 或 selection 取出套件、adapter 與選配角色，檢查版本與依賴，再分開規劃、套用及檢查 | 團隊選擇需要支援的技術範圍與是否採用規則。混合專案可選所需套件的聯集。安裝新版本或變更選配要另外決定 |
| 任務開始 | 核實明示 Skill 的原始 ID、實際入口、操作、必要工具與權限。已存專案路由可透過 [manage-skills](../../../src/tools/manage-skills.py) 核對。查資料可以沒有 Skill | 從交付物判斷是諮詢、審查、實作或升級比較。需求明確時直接採用，保留明示限制 |
| 查詢資源 | 依已選套件版本、操作允許清單、資源種類與條件、已存綁定、目標事實縮小候選。保留來源及排除依據 | 選擇此題需要的最少內容。使用者要研究新語法、審查違規、或寫可部署程式時，相關性和允許使用的範圍不同 |
| 採用或執行 | 核對綁定用途、規則 ID、權威來源摘要、工具是否可用。編譯器、Analyzer、測試各自驗證特定主張 | 由專案負責人判讀規範適用條件。模型可提出選項與代價，無權新增政策、放寬限制或替使用者改變目標 |

可重用的原理與反例留在 Knowledge。Skill 放何時查、如何用、輸出與停手條件。專案的決定、例外、業務責任及事後經驗分別回到自己的正式決策、領域資料及 Lesson。候選 Lesson 和模型記憶只提供查證方向。團隊自有知識可由已授權的專案入口另外指向，標明來源與生效範圍。相同標題或 ID 不自動覆蓋受管資源，私人文件不應因建立索引被複製進共用包。

### 先找出真正可讀的範圍

用 `git ls-files -s` 比對 [局部實作](../../../src/skills/local-change-implementer/references/knowledge.md)、[切片實作](../../../src/skills/slice-implementer/references/knowledge.md)、[審查](../../../src/skills/code-reviewer/references/knowledge.md)、[測試設計](../../../src/skills/test-designer/references/knowledge.md) 的讀取方法，四份 Git blob 相同。只比較這四項操作的 .NET 清單，逐列取相符版本、能力和操作，再保留沒有指定技術 profile 的資源，得到以下數量。

| Skill 與操作 | 清單及能力、操作均符合 | 其中 profile 為 null | 假設完全沒有 binding |
| --- | ---: | ---: | --- |
| local-change-implementer · implement | 11 | 3 | 最多 3 個導覽相關 ID |
| slice-implementer · implement | 13 | 3 | 同上 |
| code-reviewer · review | 18 | 2 | 這條讀取路徑為 0 |
| test-designer · review | 7 | 0 | 這條讀取路徑為 0 |

前兩欄為靜態計數，末欄為依方法推導的上限。假設兩包已選、檔案驗證通過且沒有其他權限限制。null 只表示資源未指定該 profile，仍需符合任務與讀取規則。

* `implement` 的特例只涵蓋 [implementation-guidance](../../../src/knowledge/dotnet/tooling/implementation-guidance.md) 和它點名、清單內、無規則 ID 的非規範參考。選工具時才讀 development-tools，要求生成時才讀 generation/README。普通容量問題可以一份都不用。選配時只有相符的 skill-guidance 產生 Skill 內副本，其他文件讀回傳的 member，仍需驗證摘要。已有 binding 的限制持續有效。
* 同樣安裝狀態下，審查不得借用實作特例。若僅一筆符合的知識綁定指向 C# 慣例，最多得到該一項，無從宣稱已讀審查路由或採用 backend 樣式。即使有規範綁定，仍要確認權威依據及條件，例如 [BDDfy 明示退出](../../../src/knowledge/dotnet/testing/test-standards.md)。
* [Problem Frames](../../../docs/knowledge-packages.md#明選-problem-frames-方法) 有獨立閱讀與特定方法導覽。讀取方法不會啟動正式產物撰寫。其餘五份 Skill 知識指引與上述四份的 Git blob 不同，不宜從四份相同就推論全庫可以套一個例外。

**實際查詢的順序很重要。** 已知操作可先用受信任的清單列出待核對 ID，尚不可宣稱已驗證。按 ID 完成原有讀取驗證後，再依範圍比對同一筆 binding 的能力、操作、執行模式、路徑區段、檔案類型、技術 profile 和用途。不要把多筆不相符的條件拼成授權。檢查 required_for_coverage 與明示要求，區分可略過的缺口及會阻擋交付的缺口。實際開檔前後重查 lock、標記、權威與所讀內容。只輸出必要候選，按需說明排除，無權檢視的內容不揭露。

既有 [專案輸入測試](../../../tests/framework_next/test_project_input_reporting.py) 區分只在操作期間保護的輸入、個別資源權威依據與全域設定。若個別權威失效，只有另一次獨立驗證成功的資源可繼續。全域設定或受管成員異動時，縮小查詢也不能略過檢查。多次查單項會反覆查共同狀態，全索引又會要求更多權威。兩者要分開量讀取量、時間與失敗範圍。

### 何時問使用者

能從已允許的專案資料查到的事先查。例如明確限定舊版編譯條件，就直接給相容解法。若使用者只求比較，可以分條件說明。要給唯一結論且同一個共享檔有兩種相斥需求時，問「這份修改需要同時支援舊服務，還是只改新版專案？」。既有決定清楚時不再詢問。遇到缺檔或未授權，說明少了什麼、影響哪個部分，先完成仍可支持的部分。

例如使用者只允許 [架構審查](../../../src/skills/software-architect/SKILL.md)，卻尚未決定誰負責永久留存。審查可以說明目前架構無法滿足哪一種留存情境，不能只因有兩個專案就斷定應拆領域。沒有明示限制且問題是業務責任時，[領域探索](../../../src/skills/domain-model-designer/SKILL.md) 可直接釐清。若責任已決、只剩相依循環，給具體架構方案。只有需要串起多個開發階段時才考慮[協調技能](../../../src/skills/software-development-orchestrator/SKILL.md)。

## 可選方案與採用順序

| 做法 | 可以改善什麼 | 代價、可攜性與停止條件 |
| --- | --- | --- |
| 維持文件與 metadata | 保留 Git 差異、說明、例外、跨工具閱讀。[測試主題表](../../../src/skills/test-designer/references/knowledge-topics.md) 與 [.NET 審查表](../../../src/knowledge/dotnet/references/review-routing.yaml) 已有具體入口 | 維護成本低，手動比對會重複。文件能達標就停在這裡。純文件環境若無法執行等價驗證，只能說明一般原理和有權閱讀的專案事實 |
| 生成小型索引 | 從實際選配投影出操作、資源 ID、條件與位置，便於找入口。可從記憶體內的清單開始 | 可跨宿主讀，須維持單一來源。依 lock、選配、包版本及產生方式失效，仍要重新核對權威與任務事實。沒有省下探索或發生過期誤導就停 |
| 選配、可解釋的唯讀查詢 | 已知操作時核對交集，預設只列必要候選、缺口及下一步，診斷時才展開原因。可共用原有讀取器 | 要有可信引擎、相依套件及執行權限。計入程序啟動、重複檢查與輸出成本。若需要另一套解析器、增加權限或不優於索引，保留較簡單方案 |
| 宿主選配整合 | 相同查詢透過 CLI、IDE 或 MCP 等管道呈現，減少漏呼叫與重複傳參 | 需逐宿主處理權限、版本、可見性與錯誤。先證明「有呼叫時有益，自然任務卻常漏用」。若只是查得不準，先改資料或查詢 |
| 自建 runtime | 在必須掌握每次推論輸入、工具授權、中斷續作或預算時，才有直接價值 | 成本最高，需承擔模型介接、執行迴圈、沙箱、憑證、記憶與故障恢復。先證實現有宿主與建置檢查無法滿足一項必要保證。這次沒有這種證據 |

首要取捨是能否在外部宿主上組合能力。選配 Skill、知識、角色與專案規則可以各自演進。組合作業不需要接管模型呼叫、工作區排程或 Workflow Board。明確的 ID 與結構化條件先用精確比對即可。若合法候選內仍常因同義詞找不到，才比較關鍵字或語意檢索。任何排名都不改變可讀範圍，也不能刪掉必要覆蓋。

### 最小可否證方案

1. **先驗算現有四項操作。** 固定相同的選擇檔、lock、成員、已准許的來源、操作與目標事實。用[案例表](evidence/cases.md)的 A 組先人工標註必須、可選、應排除及未知項，保留可接受的多條路徑。把明示 Skill 與混合專案當控制題。第一輪不擴充 schema、不新增技術知識或服務。
2. **先定位失敗層。** 若題目需要有效版本或主題，但既有 metadata 表達不了，就記為資訊缺口。用 B 組合成條件分開測，不能把新知識的收益算給查詢工具。若只是綁定失效，修正方向是由資料所有者核對，無須加強提示。若已找對內容仍誤用，轉查內容、使用方式及最終驗證。
3. **同題分組比較。** 基準沿用現有文件與驗證方法。第二組只加從同版選配生成的索引。第三組以同一批資料提供按需查詢和原因。先比給定相同操作時的結果，再比自然任務會不會用。評估者保留全量排除理由，受測者只看完成當題所需資料。各組不能共用先前答案、工具快取狀態或評分表。冷啟動與可重用狀態分列。
4. **採用門檻是建議，尚未核定。** 靜態題須逐項符合事先標註，任何一次越權讀取、放行不相容功能、把未知當已採用或漏報必要條件都退回。行為題看逐題淨得失，若只少讀檔卻增加錯答、干擾、漏問或越權，不升級。可先用兩批未見題各自比較，要求兩批均無新增重大退步，且「完成且無多問」改善，或同等品質下包含本機檢查的中位總耗時至少降低 15%，另列最慢案例與模型用量。15% 只是可討論的實用門檻，樣本少或結果不一致時維持原版。

若第一步即發現權限或驗證成本才是瓶頸，先停在文件與小型索引。若日後採用新機制，應可關閉選配、捨棄衍生資料後回到舊的驗證與導覽方式。不得因工具失效而自動改走較寬鬆的讀取方式。

## 原始討論如何改變判斷

| 脈絡 | 核對後的調整 | 仍未解答 |
| --- | --- | --- |
| 路由與修正 | [重測](../../design/skill-routing-2026-12-17/retest.md) 19 題首選 18 題符合、回答 17 題符合。[原生對照](../../design/self-correction-2026-12-18/claude.md) 的反向 6 題未補讀領域探索，仍有 5 題交付達標。保留實際操作與交付兩個觀察 | 技能交接對真實下游的淨效果，和改正時能否保留原限制 |
| 開發知識是否轉 Skill | [RELAI 的方法](https://relai.ai/blog/1-2m-github-stars-6-skills-most-made-claude-code-codex-and-antigravity-worse) 比較特定指引介入與基準，無法推導可見 Skill 數量上限。分開量安裝、可見、啟用、讀入與遵循 | 模型本來會做多少，額外方法與專案特有知識各自貢獻多少 |
| C# 效能原討論 | 從效能擴及語言行為與安全，再提出版本分流與安裝選配。保留跨版本原理，另測功能差異，不需要每種語法一個開關 | 哪些技術值得拆包，哪些只需要案例或編譯驗證 |
| C# 分支延伸 | 共同四輪只算一次。後續改以可程式化查詢為先。四份讀取方法確實相同，但 [歷史對照](../ASM-20261213-17-pnb/report.md) 顯示指引量減少約兩成時，讀檔次數反從 188 到 195、186 到 197。這不能證明查詢一定更快 | 主要成本是找入口、核對權威、還是讀到無關內容 |
| 自建 Agent | 直接對照組裝與執行兩種責任。舊的套件及安裝數量已不能代表本版，以本次 manifest 和選擇檔重新計數 | 有無跨宿主必須強制執行的要求，以及誰負責支援與復原 |

[重跑指南](../../design/skill-evaluation.md) 與[隔離更正](../../design/clarification-target-2026-12-18/isolation-update.md) 優先於較早的成功摘要。最早 21 加 27 個工作階段曾取得提示，退出獨立效果判讀。另一次 47 個中性工作階段未命中特定線索，仍有可見性限制。後續 54 和 81 個工作階段都帶入專案歷史。自我修正的桌面 24 個工作階段也須和純文字、其他宿主分列。[另一次 24 對比較](../../design/correction-scope-2026-12-18/README.md) 最終達標從 14 變 18，候選版卻有 5 對新增多問，事後補算的達標且無多問兩版同為 11。各批分母與可見性不同，不合計為成功率。現有證據支持保留基準，沒有支持加一個全域 Router 或強制每次重讀。

## 相關議題及範圍

2026-12-19 唯讀查核 GitHub，以下為當時的關聯，未建立新工作或指定版本。

* [#705](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/705) 關心實際採用，已完成的 [#724](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/724) 與 [#736](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/736) 可提供減少誤讀與權威有效期的對照。
* [#648](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/648)、[#737](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/737) 涉及流程分流與部分安裝。已核對 [#752](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/752) 與 #751、#753 至 #757 均以 Not planned 關閉。[PR #758](https://github.com/YuChia-Wei/ai-collaboration-framework/pull/758) 保留研究，沒有採用候選文字。
* [#149](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/149) 與 [#168](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/168) 是分發 CLI。可借鏡封裝與唯讀預覽。日常知識查詢有自己的成本與權限問題。[#486](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/486) 涉及專案記憶，召回內容另需驗證時效。
* [#566](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/566)、[#569](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/569)、[#600](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/600) 涉及工具提供者與版本。[engineering-policy](../../../src/skills/engineering-policy/tools/policy.py) 已能按操作與觀察列出 eligible 和 gaps，結果仍是未執行。可借用這種解釋方式，不能用工具可執行性推論目標語言或知識適用性。

## 驗證與限制

依固定版本的 Git 路徑、blob、YAML/JSON、實作與相關測試定義交叉核對。計數及引用試算只讀取追蹤檔。未建立索引、執行安裝、建置範例、重跑歷史評分或呼叫外部模型。本次沒有產品行為變更，檢查範圍為報告結構、連結、去識別與 Git 差異。初次全庫 `validate-assessment-artifacts.py` 回報 154 筆歷史診斷，與起點以相同驗證器及所需追蹤輸入重建的輸出逐位元相符。單獨驗證本筆通過。這是作者的靜態評估，未經獨立覆核。
