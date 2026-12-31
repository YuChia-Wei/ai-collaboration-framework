# 知識套件選配與 skill 效果

[回手冊首頁](README.md) · [安裝步驟](installation.md) · [Skill 目錄](skills/README.md)

## 先說結論

目前來源 catalog 的 [skills](skills/README.md) 都可以在未安裝知識套件時使用，前提是各自
作業需要的專案規則、輸入、工具、設定與授權齊備。**不安裝知識不會讓
skill 自動失效，但會減少下列 skills 的套件專業覆蓋。** 如果任務明確要求
該覆蓋，就要補齊依賴或把該部分列為 unavailable／blocked，不能說完整完成。

目前十一個 presets 都明確設定 `knowledge: []`。包含 `complete`、
`engineering`，甚至名為 `knowledge` 的 preset，都不會自動安裝工程知識。
`knowledge` preset 選的是 ADR／Lesson 撰寫能力。要知識套件，請另外編輯
安裝 selection 的 `knowledge` 清單，依[安裝說明](installation.md)重新產生 subset。

`knowledge` 和 `complete` 也都沒有預選 `ai-context-init`。單獨選取 init 就能
建立入口、缺少的協作基線與第一個任務指引。即使專案曾使用相同 preset，
仍要[分別確認選取內容、安裝狀態與採用範圍](skills/ai-context-init.md#如何判斷知識是否可用)。
套件可供參考，不代表其中的規則已採用。

[ui-ux-designer](skills/ui-ux-designer.md) 的網站設計與審查方法隨 skill
提供。兩個操作皆可只依使用者情境或提供的畫面進行，沒有知識包綁定。

## 如何依工作問題找知識

[軟體產品開發知識總覽](../src/knowledge/README.md)提供三個入口。
需要釐清產品行為或責任時，先看[共用開發方法、規範與範本](../src/knowledge/engineering-common/README.md)。
要確認哪些錯誤會漏掉，從[測試與驗證](../src/knowledge/testing/README.md)開始。
已選定實作平台，再由[技術知識](../src/knowledge/technology/README.md)找到該平台的指引。
分類方便找資料。安裝時請使用下表的套件 ID，無須選取整個分類。

**軟體工程涵蓋需求、設計、建構、測試、維運與維護。** 這些工作還會用到品質、安全、
流程、管理與成本評估等知識。[IEEE Computer Society 的 SWEBOK 指南](https://ieeecs-media.computer.org/media/education/swebok/swebok-v4.pdf#page=40)
把測試列為一個知識領域。團隊整理產品開發資料時，也可以依要做的決定尋找方法。

| 當前問題 | 適合的知識 | 工作成果 |
| --- | --- | --- |
| 使用者需要什麼？哪個例子能分辨兩種需求解讀？ | 協作探索、實例規格化（SbE） | 由產品負責人確認的案例、規則與尚待決定的問題 |
| 哪個領域概念負責維持這條規則？ | 領域驅動設計（DDD） | 共用語言、責任邊界與不變條件 |
| 團隊如何把同一個例子說清楚並持續檢查？ | 行為驅動開發（BDD） | 共同理解的行為，視需要連到可執行的檢查 |
| 哪種錯誤會漏過？需要走到哪個入口、觀察什麼？ | 測試設計、測試資料、變異測試、端對端驗證 | 案例、判準、資料、執行結果與證據限制 |
| 如何在選定的技術上實作與執行？ | .NET、Rust 等技術知識 | 符合該專案的實作、工具用法及技術限制 |

這些問題可以重疊，沒有固定先後順序。例子可以從需求討論一路用到自動化測試。
沿用同一個識別碼即可，產品決議留在規格，測試設計記錄要驗證的風險。
參見[登入失敗次數的例子](testing.md#從例子到測試判準)。

下表的 `engineering-common` 是「共用開發方法、規範與範本」的安裝 ID。
不同專案可以分開選用測試和技術知識。套件邊界反映安裝需求，同一學科可以跨多個套件。

## 各套件分別提供什麼

下表是目前來源版本；下載成品與已安裝專案仍以各自 catalog／lock 為準。
來源版本更新不代表已發布或自動升級。

| 套件 | 內容與適用範圍 | 相依與限制 |
| --- | --- | --- |
| `problem-frames@0.1.0` | Problem Frames 方法、世界／機器／現象與證據界線、原創跨系統非同步案例 | 無相依，可單獨選取；不是 CBF 工具或專案規範 |
| `engineering-common@0.5.0` | 共用開發方法、規範與範本，包含協作探索、SbE、DDD、BDD、GWT 步驟交接、領域語言、context map、event catalog 與 runbook | 可單獨選取，技術選擇與規則採用由專案決定 |
| `dotnet@0.3.16` | 共通 C#／.NET、Web API、選用 DDD/CQRS、persistence、messaging、testing 與工具指引，共 60 個檔案 | 必要相依為 `engineering-common@0.5.0`；依目標已採用的技術選讀，沒有完整 Worker／Console／MQ consumer 實作 |
| [testing@0.1.0](testing.md) | 一般測試交接、變異測試方法、E2E、測試資料與隔離、跨實作驗證、效能證據與完整案例 | 可獨立選用，無相依 |
| [rust@0.1.0](rust.md) | 語言邊界、資源生命週期、工具與離線範例 | 可獨立選用，無相依 |

## 依任務選用測試與語言知識

**資料夾方便選讀，套件決定安裝範圍。** `engineering-common` 以 `bdd/`、`ddd/` 和
`discovery/` 整理共用開發方法。選了這個套件，實際讀取仍依任務與綁定篩選。
`dotnet` 必須搭配 `engineering-common`。E2E、資料管理、跨實作與效能驗證另有單獨使用的需求，
因此 [testing](testing.md) 保留自己的安裝選項。使用 .NET 的專案可以只沿用原來的工程與平台規範。

| 工作 | selection 的 `knowledge` | 讀取範圍 |
| --- | --- | --- |
| 只整理一般測試交接、變異測試、E2E、資料和證據 | `["testing"]` | 無須其他套件、BDD 或指定語言。 |
| 用例子釐清需求或對照 GWT 步驟 | `["engineering-common"]` | [SbE](../src/knowledge/engineering-common/discovery/specification-by-example.md) 和 [GWT 交接](../src/knowledge/engineering-common/bdd/gwt-test-handoff.md) 可分開綁定。 |
| .NET 專案加測試方法 | `["dotnet", "engineering-common", "testing"]` | 保留原來的 .NET 規範。只在測試問題需要時查共用方法。 |
| 只讀 Rust 或同時設計測試 | `["rust"]` 或 `["rust", "testing"]` | 各自獨立，按題目選讀。 |
| 同時維護多種實作 | `["dotnet", "engineering-common", "rust", "testing"]` | 依專案已確認的技術、路徑與本次操作篩選。 |

[測試知識的分工](testing.md#既有資源要不要搬)依任務列出行為範例、交接和執行證據的維護位置。
原有資源 ID 保留，一般交接與變異測試方法的[綁定套件需改成 testing](installation.md#測試資源的綁定遷移)。
[Rust 知識](rust.md)保存語言細節及可重驗的例子。
`testing` 與 `rust` 都能單獨選取供人閱讀，沒有規範性規則，也不會安裝測試平台。

| 使用者 | 能力與操作 | 讀取條件 |
| --- | --- | --- |
| `test-designer` | `test-design` 搭配 `design` 或 `review` | 需要相符的已存綁定。設計與審查分別核對。 |
| `code-reviewer` | `review` 搭配 `review` | 需要涵蓋程式審查的綁定。測試設計的審查綁定不能通用。 |
| `code-implementer` | `local-change` 或 `implementation` 搭配 `implement` | 依工作範圍核對。只有符合[導覽例外](#依選擇配置-skill-參考)的導覽及其點名的非規範資源可在無綁定時按需讀取。 |

例如同一份 BDD 自動化指引已安裝，專案只綁定 `test-design` 的 `review`。
此時 `test-designer` 能按綁定審查測試設計，`code-reviewer` 仍缺少程式審查所需的綁定。
這不影響直接查閱專案提供的設計與程式。需要額外知識時，再查[綁定對照](installation.md#選用-bdd-自動化與範例)。

以下是供 `test-designer` 設計 `tests/e2e/` 內 Markdown 測試文件的 `bindings` 單筆範例。
要審查設計或處理其他路徑，需依實際需求調整。只選套件時，不足以宣稱此操作讀過這些資源。

```json
{
  "id": "journey-design",
  "package": "testing",
  "resources": ["member:e2e.md", "member:test-data.md"],
  "use_as": "knowledge",
  "selector": {
    "capabilities": ["test-design"],
    "operations": ["design"],
    "path_prefixes": ["tests/e2e"],
    "technology_profile": null,
    "file_types": ["md"],
    "execution_modes": ["direct"]
  },
  "authorities": [],
  "required_rule_ids": [],
  "required_for_coverage": false
}
```

## 怎麼判讀規則與範例

先確認專案採用了哪些規則，再看規則的適用條件。以下用目前來源的三種情境說明。

| 情境 | 如何判斷 |
| --- | --- |
| 只要求評估，或還要保存報告 | 對話內分析無須建立檔案。需要保留時，依專案規則選擇位置。保存報告本身不授權修改受評內容。見[共通規則目錄](../src/knowledge/engineering-common/engineering-rule-catalog.yaml)的 `ASSESSMENT-ARTIFACT-001`。 |
| .NET 團隊已明確選擇不使用 BDDfy | 採用測試規範後，`TEST-GWT-001` 要求情境具備前提、動作與可觀察的斷言。`TEST-BDDFY-001` 則規定使用案例及整合測試的預設工具。明確退出後仍可用純 xUnit 表達相同行為。 |
| 測試已刪除的產品不能改名 | 先讓產品進入已刪除狀態，再用合法名稱嘗試改名。依專案契約核對例外或失敗結果，並確認原狀態和待處理事件都保留。識別碼沿用專案型別，共用儲存空間時要隔離測試資料。見 [.NET 測試範例](../src/knowledge/dotnet/testing/test-standards.md)。 |

### 同樣是 7 除以 6，何時用 GWT，何時用 3A？

先看測試要保護的決定。假設出貨人員要把訂單一次出完，並且盡量少用箱子。
每箱最多裝 6 件，7 件就需要 2 箱。只出 1 箱會少裝，出 3 箱則浪費包材。
這些數字和理由都只用於示範，實際案例要回到需求或驗收條件確認。

| 要驗證的行為 | 採用本套 .NET 測試規範後的寫法 |
| --- | --- |
| 出貨時要備幾箱 | 用 Given／When／Then（GWT）保留業務情境。即使只有一行算式，也要從具名步驟或等效的流暢式呼叫看出訂單、出貨動作與預期箱數。 |
| 通用整數除法遇到餘數時向上取整 | 若只需驗證這個數學性質，且沒有指定情境或步驟要求，可以用 Arrange／Act／Assert（3A）直接檢查結果。 |

兩種測試都可能得到 2。只驗除法，抓不到出貨流程傳錯容量。只在程式碼加上
GWT 註解，仍缺少情境步驟。即使用了具名步驟，單驗箱數非負也會放過 1 箱與 3 箱。
審查時要分開看情境表達和斷言能抓到的錯誤。參閱[兩種 xUnit 寫法與拒絕案例](../src/knowledge/dotnet/testing/test-standards.md)。

### 搭配 ArchPrecept

要在建置時檢查 .NET 領域模型，請看[搭配 ArchPrecept](archprecept.md)。
專章示範如何選用 Analyzer 或 Contracts，從兩筆診斷找出直接寫入訂單數量的位置，
再用行為測試驗證修改結果。選取 `dotnet` 知識包不會自動安裝這些 NuGet 套件。

`.NET` 套件包含 EF Core、Dapper、PostgreSQL、Wolverine、RabbitMQ、Kafka、
Outbox、Event Sourcing 等參考，不會因此替專案選定所有技術。
Event Sourcing 等條件規則仍需條件成立；BDDfy／mocking 選擇仍由目標專案決定。
知識套件提供規範、情境示範與產生工具指引。C# snippets 與 `dotnet new` 範本
由獨立的 generation 發行成品提供。請依目標專案的需求選用與驗證。

`dotnet-backend` 自 `0.1.8` 起修正既有 `MAP-EVENTS-001` 的重建事件生命週期，
移除通用強制 Clear 與必要業務狀態反序列化失敗後繼續成功的指引，並補明
query reader／read-model projector 的責任與恢復條件。若舊目標專案已接受不同
失敗政策或依賴 Clear，採用前須列出受影響重建、dispatcher／repository 呼叫及
遷移方式，由目標所有者處理衝突；安裝或 pin 更新不會替它作決定。
`dotnet@0.3.6` 新增 ArchPrecept `0.1.0` 的選配相容指引，CT-005 生成入口改用五個
Contracts 的精確套件參考，支援 SDK 8／net8.0 與 SDK 10／net10.0 consumer。
原 `0.0.3-preview` 來源、雜湊及結果保留為歷史證據；既有生成檔案仍由目標團隊維護，
升級時移除 `PublishedContractsDir` 與 ES 上的 `ClearDomainEvents` 呼叫，改驗證
事件來源／可編輯 buffer 的能力分離。[可執行範例與遷移](../src/knowledge/dotnet/testing/domain-contract-examples.md)
列出匿名 restore → build → 五項核心測試，以及 package-free 對照。
Analyzer-only／自有契約與完全不用套件仍成立；此來源變更不代表發布或安裝完成。
Provider 的範本、片段與不可用能力見[選配映射](../src/knowledge/dotnet/tooling/generation/README.md#optional-archprecept-provider-planning)，
未實作 #566 通用 provider 平台。這也是本次來源變更的遷移與發行影響紀錄，沒有分配 Framework release 版號。

`dotnet` 提供[低依賴開發指引](../src/knowledge/dotnet/tooling/development-tools.md)。
以目標 SDK、Git 與既有 AI CLI 開始，依介面或規格實作，再按實際變更驗證與審閱。
IDE 與 generation bundle 依操作需要選用。`code-implementer` 的通用入口保持技術中立。
選用此套件後，實作技能的 `references/knowledge/dotnet/tooling/` 會多出一份
`implementation-guidance.md`。Codex／Claude 可依 `implement` 操作按需讀取該短指引，
再透過 installed-resource protocol 讀取它指向的 `tooling/development-tools.md` 等資源。
來源驗證不等於實際任務試行或目標安裝完成。

## 如何驗證測試判別力

先說出一個可能寫錯的條件，以及哪個可觀察結果應該改變。設計者可先指出
缺口，實作者在獲准的隔離副本比較正確與錯誤的實作，審查者再核對失敗原因。
即使沒有安裝知識包，仍可依專案規則進行這些判斷。

| 需要回答的問題 | 可以選讀的資源 |
| --- | --- |
| 過期改名會清空舊回條，為什麼測試還通過？ | [Testing 的變異測試方法](../src/knowledge/testing/references/mutation-testing.md)示範如何準備非空歷史，區分測試資料、斷言與預期來源的問題。 |
| 日期判斷少了等號，哪一個測試抓得到？ | [.NET 限定範圍的 Stryker.NET 實例](../src/knowledge/dotnet/testing/mutation-testing.md)示範如何從 JSON 找到同一個變異，再核對失敗的資料列。 |

例如既有期間從 12 月 28 日開始，前一期結束於 27 日可接受、29 日應拒絕。
這兩筆都無法區分 `開始日 <= 結束日` 與 `開始日 < 結束日`。加上 28 日當天，
檢查拒絕及修訂值不變，才能驗證這個邊界。若工具沒有產生該變異，保留
未驗證的結論。專案自行選用工具、排除範圍與門檻，安裝知識包不會啟動掃描。

## 從 dotnet-backend 遷移到 dotnet

自 `0.3.0` 起，package 身分為 `dotnet`。遷移時需明確選取 `dotnet`。
`knowledge` 選擇、binding 的 `package` 及 `member:<path>` resource IDs 必須明確遷移。
`engineering-rule-catalog` resource ID、既有 11 個 rule IDs、catalog 的
`engineering-rule-catalog-dotnet-backend` 身分與既有 `dotnet-backend` 規則 profile
保持不變。不可把 binding selector 的 `technology_profile` 一併改為 `dotnet`。

來源另增加 `AGGREGATE-MUTATION-001`、`AGGREGATE-PURITY-001` 與
`AGGREGATE-CLOCK-001`，分別說明 Root 修改入口、Entity 不做 I/O／注入服務與
由應用層取得時間再傳值。指令自我驗證及拒絕保持狀態／事件的契約沿用
`CONTRACT-SEMANTICS-001`；完整快照／專用還原入口沿用 `MAP-EVENTS-001`，
ES replay 仍由 `AGGREGATE-ES-001` 管理。這些是來源規範與範例更新，
不是已發布、目標已採用或 analyzer 已實作的證據。

`dotnet@0.3.16` 與 CT-005 範例對應 ArchPrecept 0.3.0。已安裝 Analyzer 的專案即使沒有設定檔，官方 Entity 持有時鐘也可能使建置失敗（APDDD1030）。升級時請核對[預設檢查、自有角色映射與報告格式](archprecept.md#既有專案升級與其他-net-規範)。命令拒絕後的狀態與事件、快照還原仍須以行為測試確認。[診斷對照與人工審查範圍](../src/knowledge/dotnet/tooling/on-demand-mechanical-validation/diagnostic-mapping.yaml)

CT-005 範本的五個 Contracts 參考同步更新至 `[0.3.0]`。既有生成專案可一起更新五個版本，依所用 SDK 重跑範例；選用 Contracts 不會安裝 Analyzer。[下游驗證方式](../src/knowledge/dotnet/testing/domain-contract-examples.md)

`dotnet@0.3.8` 以訂單、採購與收貨重播說明每個業務事實的取時邊界。
想驗證可機械辨識的部分，可依[聚合讀鐘範例](../src/knowledge/dotnet/tooling/on-demand-mechanical-validation/recipes/analyzer-project.md#run-the-aggregate-clock-example)
在獨立目錄執行 Roslyn 測試。此範例只需 .NET 與所列測試相依套件，無須安裝 ArchPrecept。

先保存現有 lock、managed bytes、專案自有內容與舊成品，再以選定新成品的
catalog identity 準備 selection 副本。將 package 改為 `dotnet`，保留其他選擇、
authority、rule IDs、path selectors 與 execution modes。依本次所需內容選擇新
resource；合併或拆分不是自動擴大 allowlist 的理由。

常用路徑對照如下；兩欄均為 package 內相對路徑，對應的 resource ID 加上 `member:`。

| 舊路徑 | 新路徑或處置 |
| --- | --- |
| `standards/DESIGN-BY-CONTRACT.md` | `core/design-by-contract.md` |
| `standards/POLICY-RATIONALE.md` | `references/policy-rationale.md` |
| `standards/coding-standards.md` | 一般 C# 選 `core/csharp-conventions.md`；架構、測試與訊息內容分別選其 owner |
| `standards/USECASE-COMMAND-HANDLER-RELATIONSHIP.MD` | Use Case 契約併入 `architecture/ddd-cqrs/usecase-standards.md`；HTTP 邊界與理由分別在 controller 與 rationale |
| `standards/coding-standards/aggregate-standards.md`、`usecase-standards.md`、`reactor-standards.md` | 同檔名移到 `architecture/ddd-cqrs/` |
| `standards/BUILDING-BLOCKS-RECONSTRUCTION-CONTRACT.md` | `architecture/ddd-cqrs/building-blocks-reconstruction.md` |
| `standards/project-structure.md` | `architecture/ddd-cqrs/project-structure.md` |
| `standards/coding-standards/controller-standards.md` | `application-types/web-api/controller-standards.md` |
| `standards/coding-standards/` 中 repository、mapper、projection、archive standards | 同檔名移到 `integration/persistence/` |
| `standards/coding-standards/transactional-messaging-standards.md` | `integration/messaging/transactional-messaging-standards.md` |
| `source-includes/domain/` | 已退役。領域模型與聚合的概念可參照 `architecture/ddd-cqrs/aggregate-standards.md`。由目標專案維護已複製的程式碼及其引用。 |
| 舊 BDD step-method 範例 | 已退役。可使用 `engineering-common` 的 `bdd/gherkin.md` 指引檢查情境。原 step-method 沒有等價的可執行替代範例。 |
| `standards/coding-standards/test-standards.md`、`review/test-scenario-review.md` | 同檔名移到 `testing/` |
| `review/review-routing.yaml`、`design/design-routing.yaml` | 同檔名移到 `references/` |
| `legacy-guidance/spec-compliance-validator/references/` 三份文件 | 同檔名移到 `references/legacy-dotnet-compliance/`，仍需明確 legacy 選用 |
| 歷史 role YAML／prompt | 已退役，沒有 executable alias；改選現行 skill 與所需技術 reference |
| `tooling/generation/`、`tooling/on-demand-mechanical-validation/` | package 內路徑保留；後者仍為 reference-only |

完整來源處置及公開版本差異見
[122 檔處置清單](../.dev/assessments/ASM-20261109-23-dnr/file-disposition.md)與
[公開成員對照](../.dev/assessments/ASM-20261109-23-dnr/evidence/published-member-map.csv)。
它們保留更名前的評估基準；目前可用 resource 以新包 metadata 為準。

使用同一成品內的 engine／catalog／pin 執行 derive、inspect、plan，審閱舊 managed
members 的移除與新 members 的增加。遇到未轉換 ID、managed drift、未知同名檔案或
未完成維護狀態時保留拒絕結果，依原恢復程序處理；不刪檔繞過檢查、不手改 lock。
目標自有 AGENTS、文件、skill/sub-agent、腳本及已複製的程式碼需另行核對，installer
不會自動決定或改寫這些引用。核准的 apply 完成後，再 inspect 並讀回實際選用資源。
依起始版本及實際 selection 核對既有 skill 與知識選擇。遷移時只更新受影響的
knowledge 選擇與 binding 的 `package` 欄位，保留 `technology_profile: dotnet-backend`。
若人工修改 authority 文件，對定稿檔案的原始位元組重算 SHA-256，並更新所有引用
同一份文件的 `authorities[].sha256`。用更新後的 selection 重新 derive／plan，再核對
實際套用的引用及 digest。

公開 v0.21.0（knowledge 0.1.6）及 v0.22.0（0.1.9）都採 Catalog 1／Engine 2，
但這不是更名後升級通過的證明。兩條直接升級試驗維持獨立工作，不加入常態測試矩陣；
本次來源整理不宣稱它們已通過。舊 `examples/`、`source-includes/` 在更名前已退役，
已複製的程式碼不會隨 managed knowledge 更新，替代能力也不保證完整等價。

## 哪些 skills 會失去完整的配套效果

`capability` 標示工作類型。例如 `test-designer` 和 `code-reviewer` 都能執行 `review`，
前者審查測試設計，使用 `test-design` 能力，後者審查程式，使用 `review` 能力。
配套規範覆蓋須同時符合 operation、resource selectors、skill allowlist、
選定 binding 與已安裝版本／成員。目標專案的 adopted authority 決定規則是否適用。
allowlist 不能單獨授權採用規則，套件存在也不代表資源適用於所有操作。

測試與 Rust 的影響見[選用表](#依任務選用測試與語言知識)。以下三包的版本分別為
`engineering-common@0.5.0`、`dotnet@0.3.16` 與 `problem-frames@0.1.0`。宣告與 resource allowlist 以當前各 skill metadata 核對，不另維護易漂移的引用總數。
這不是實際已採用的 target binding 數，也不是執行過的檢查數。

| Skill／操作 | 缺少 `engineering-common` | 缺少 `dotnet` | 缺少 `problem-frames` | 仍可做的工作 |
| --- | --- | --- | --- | --- |
| [requirement-author](skills/requirement-author.md) `explore`／`draft`／`normalize` | 所選探索、SbE、BDD 與 DDD 方法覆蓋不可用 | 無直接 .NET binding | `explore`／`draft`／`normalize` 的明選 Problem Frames 方法不可用 | 依 caller 來源探索與整理需求；保留已決事項 |
| [test-designer](skills/test-designer.md) `design`／`review` | 共通工程 catalog、SbE、BDD 方法與邊界、Gherkin 表述及 GWT 交接準則不可用 | .NET catalog、測試規範、正式 Test Spec 與 Gherkin 儲存指引不可用 | 無直接 consumption | 依提供的需求與專案慣例設計、審查驗證案例 |
| [code-reviewer](skills/code-reviewer.md) `review` | 共用規則目錄、BDD 自動化與 GWT 步驟交接指引不可用 | .NET catalog、DbC、aggregate／repository／test／use-case 規範覆蓋不可用 | 無直接 consumption | 對照預期行為與目標規則找程式缺陷 |
| [domain-model-designer](skills/domain-model-designer.md) explore/design/review | DDD、語言、Context Map、BDD 方法覆蓋不可用 | design/review 的 aggregate／DbC 覆蓋不可用 | 無直接 consumption | 依 caller sources 探索／設計／審查領域模型 |
| [software-architect](skills/software-architect.md) design/review | 技術選擇與邊界／review 方法覆蓋不可用 | building blocks、DbC、messaging、usecase、project structure 覆蓋不可用 | 無直接 consumption | 依接受模型與限制設計軟體機制 |
| [user-story-author](skills/user-story-author.md) plan/draft/normalize/review | 所選 SbE、discovery/formulation 覆蓋不可用 | 無直接 .NET binding | 無直接 consumption | Story 與 AC authoring/review |
| [spec-author](skills/spec-author.md) draft/normalize | SbE、BDD formulation、DDD discovery/tactical 與 authoring boundary 不可用 | 無直接 .NET binding | `draft`／`normalize` 的明選 Problem Frames 方法不可用 | 依 accepted design 表達系統契約與例子 |
| [code-implementer](skills/code-implementer.md) `implement` | 共用規則、協調實作時的 BDD 自動化與 GWT 步驟交接指引不可用 | .NET 規範、契約設計、交易訊息及工具指引不可用 | 無直接 consumption | 依專案契約處理局部或協調修改 |

對 test-designer、code-reviewer 與 code-implementer 而言，省略 `testing` 會少了
一般交接、變異存活原因分析與回條實例，省略 .NET 包會少了 Stryker.NET 報告判讀實例。
三者仍可依已確認的規則判斷一個具體錯誤能否被測試發現。

未列於上表的 skills 沒有直接宣告上述三包的 knowledge consumption；這不表示任務無需
目標專案的領域、規則、事實或其他所選能力。

例如 `spec-compliance-validator` 仍須有明確 criteria 和 authentic evidence；
`pr-author` 的 provider 操作仍需正確設定與授權；orchestrator 若選到
`code-reviewer` 的 .NET 專業審查階段，仍會受到該階段的知識缺口影響。
「沒有直接宣告依賴」不等於所有任務都不需要外部資訊或其他能力。

## 安裝、讀取與採用是三件事

1. **安裝內容：** selection 選到套件，subset 包含內容，installer 寫入
   `.ai/core/knowledge/<id>/`，lock 保存實際 identity 與成員。
2. **讀取參考：** skill 只讀與本次操作有關、已驗證的 installed resource。
   Metadata allowlist 不要求每次載入整包知識；缺少 lock、檔案 drift 或不明
   authority 時，不能偷偷改讀來源庫檔案補足。
3. **採用規範：** selection 的 `bindings` 與專案 authority 決定某條規則在什麼
   capability、operation、execution mode、path、technology、file type 下適用。
   安裝檔案或在 prompt 寫「遵守 .NET 規範」不會自動完成所有規範採用。

局部與協調實作共用同一入口。程式實作、程式碼審查及測試設計與審查都可單獨使用。只依專案規則工作時，直接進入該操作即可。當任務或專案要求使用套件知識時，才查閱該技能內的 `references/knowledge.md`。例如，只允許 `design` 的綁定無法用於測試審查，須確認綁定也涵蓋 `review`。`code-implementer` 的[導覽例外](#依選擇配置-skill-參考)只提供查找指引，不能據此宣稱已採用規範。

若只是需要參考範例，可以明確要求「作為 guidance，保留專案既有決策」。
若要宣稱符合配套規範，先選定採用規則、authority 的路徑／digest／selector
與實際範圍，再儲存對應 binding；**不要複製另一個專案的雜湊或採用清單**。
Binding 欄位與設定方式見[安裝說明](installation.md)。

典型使用要求：

```text
使用 code-reviewer 審查指定 commit 的訂單取消流程。
此專案沒有安裝 engineering-common 或 dotnet。
請依我提供的契約與專案規則審查，列出實際覆蓋；不要宣稱完成套件的 .NET 專業覆蓋。
```

```text
使用 code-implementer 實作已接受的庫存保留行為。
請確認安裝 lock 與此操作的已採用知識 bindings，
只載入符合目前路徑與技術條件的資源；列出缺少或無法驗證的專業覆蓋。
沿用專案選定的 persistence、transaction 與測試工具。
```

## 依選擇配置 skill 參考

知識套件可把精簡專用指引宣告成 `skill-guidance` 資源。只有該套件出現在
selection 的 `knowledge`、精確版本符合，且 skill 的 `knowledge_consumption`
allowlist 包含該資源並有相符 operation 時，subset 才把 Markdown 原文複製到
共用 skill 的 `references/knowledge/<套件>/<成員>`。一般 `knowledge` 資源
仍按需讀取，不會整包複製到 skill。生成器不依 `.NET` 或其他套件名稱判斷；
未選套件不產生參考檔，未宣告消費的 skill 也不會收到它。

例如選用 `dotnet` 後，`code-implementer` 會多出一份導覽。

```text
.ai/core/skills/code-implementer/
  SKILL.md
  references/
    implement.md
    knowledge/dotnet/tooling/implementation-guidance.md
```

`SKILL.md` 與 Codex／Claude runtime 入口不因知識選擇而改寫。既有操作方法
提供通用讀取入口，先驗證 installed-resource index，再依可讀資源、operation
及本次任務選讀適用參考，並核對複製檔與知識來源的 SHA-256。不把整個目錄
預載入上下文；選用不代表已讀取、規則採用或工具安裝。

讀取一般資源時，索引的 `member` 已包含套件路徑，從專案根目錄使用一次即可。
例如 GWT 交接的 ID 仍是 `member:references/GWT-TEST-HANDOFF-CONTRACT.md`，
索引回傳的檔案則是 `.ai/core/knowledge/engineering-common/bdd/gwt-test-handoff.md`。
只有查找 Skill 內的導覽副本時，才用 `resource.path` 接在該 Skill 的 `references/knowledge/<套件>/` 後面。

副本的用途是讓依選用內容配置的短導引位於 skill 的參考目錄，讓共用操作方法
有固定的相鄰導航位置；知識包中的原檔仍是內容來源。這不是繞過 reader 的
捷徑，也不表示 runtime 會自行掃描或讀取該目錄。直接讀知識包可省去副本，
但不提供目前選定的 skill 參考目錄配置方式。

此設計會增加每個消費 skill 的短檔儲存副本，以及共用操作方法中的固定
導航文字；詳細知識仍按需讀取。檔案存在、位元組一致與實際任務中的讀取
行為是不同證據，目前不以副本機制宣稱 token 節省或已完成 runtime 使用驗證。

套件作者需將指引檔同時列入 content members、resources 及 distribution
manifest。`skill-guidance` 使用同類型的 `.md` 成員、空 `rule_ids` 及
`technology_profile: null`；它提供操作導引，不宣告規則採用。
每份限 8 KiB UTF-8，內容為自足文字，可使用 inline code 與 resource IDs。
格式排除 BOM、front matter、方括號、角括號、來源 checkout 與主機絕對路徑，
避免搬移後的 Markdown 相對連結指向錯誤位置。

目前路徑檢查是對整份文字做大小寫敏感的子字串比對：`src/`、`.dev/`、
`.ai/assets/` 出現在一般文字、inline code 或範例中都會被拒絕；即使描述的是
目標專案也相同。另拒絕磁碟機絕對路徑、`file://` 與雙反斜線。這是受限格式，
不是能辨識任意路徑語意的解析器。請使用宣告的 resource ID，或寫成
「目標專案的來源目錄」；不要改用其他拼法來繞過不可攜路徑限制。

實作 skills 透過 installed-resource protocol 驗證指引及它指向的參考。空
`rule_ids` 的非規範參考可依 skill 的 allowlist、operation 和任務按需讀取，
無須另存 binding。採用規範仍須符合目標專案的 binding 與 authority。

`content-package.yaml` 的 `references` 描述資源關聯與依賴，不授予讀取或
規範採用資格。建置會檢查 guidance 自身的種類、空 `rule_ids`、格式與引用
閉包；目前沒有全面禁止其引用規範性資源，也不解析任意文字是否暗示規範
採用。操作方法仍須逐項判斷：只有空 `rule_ids` 且種類不是 `normative-rule`
或 `rule-catalog` 的資源，才可能在符合 allowlist、operation、任務及既有
binding 限制後走免新增 binding 的導覽路徑。提及規範資源不等於採用它；
所需 binding／authority 缺失時，不得把該規範回報為已覆蓋。

因此，不把所有 `references` 都限制成非規範性資源。若未來需要建置端驗證
「哪些引用可免 binding 讀取」，應先明確區分該用途與一般資源關聯，再設計
對應宣告和檢查；單純檢查引用目標種類不能證明模型實際遵守讀取條件。

原始 skill 與知識 payload 保持來源位元組；受管理的參考副本保留來源身分，
經 subset 重算驗證其目的地、消費資格及內容。修改 selection 後，重新 derive，
檢查 plan，再經既有 apply／inspect 更新；取消選用會移除未漂移的參考副本，
主文保持相同。使用者修改過的 managed 檔案仍受既有 drift 檢查保護。
不手改 managed 檔案或安裝 lock。新資源種類與參考 binding 需要支援它的引擎；
舊引擎會拒絕未知宣告。沒有這種資源的既有 catalog 保持原有輸出。

## 選配建議

- 一般文件、需求、ADR／Lesson、backlog、context 維護：先只選 skills。
- 想使用 Problem Frames 非規範方法：明選 `problem-frames`；實驗性 CBF 作者是另一項安裝選擇。
- 想使用共通工程方法：加 `engineering-common`，按任務選讀，按專案決策採用規範。
- .NET 後端希望取得 framework 配套架構／實作／審查效果：兩包一起選，
  再配置適用 bindings；不要只以套件已安裝作為驗收。
- 非 .NET 專案：不必因為選了架構、BDD、review 或 implementer 就安裝 .NET 套件。
  請提供該專案自己的技術規則。

## 核對來源

- [共通知識說明](../src/knowledge/engineering-common/README.md)及
  [metadata](../src/knowledge/engineering-common/content-package.yaml)
- [.NET 知識說明](../src/knowledge/dotnet/README.md)及
  [metadata](../src/knowledge/dotnet/content-package.yaml)
- [Problem Frames 方法說明](../src/knowledge/problem-frames/README.md)及
  [metadata](../src/knowledge/problem-frames/content-package.yaml)
- 各 skill 手冊連到實際 `skill-package.yaml`；安裝後應核對安裝副本，
  不以 source HEAD 取代已安裝版本。

此表是宣告與使用契約盤點，沒有量測模型輸出品質或推論出各 skill 的效能百分比。

## v0.19.0 的共通方法與版本邊界

v0.19.0 的 `engineering-common` 已包含資源所有權、技術選擇、
skill／sub-agent 分類與外部 AI 回饋方法。入口是
[來源知識目錄](../src/knowledge/engineering-common/README.md)。
這些資源已列入 v0.19.0 的 Release manifest；沒有回填 RC4 ZIP。
本來源專案沒有自我安裝知識包，來源可讀、成品可用與專案採用是三件事。
新增的共通方法不會自動改變各 skill 的 consumption 宣告或目標專案的規則採用；
仍以所選版本的 metadata、installation lock 與專案 bindings 為準。

## 明選 Problem Frames 方法

在所選成品的 selection 中設 `"knowledge": ["problem-frames"]` 即可單獨
取得方法，不需 skills；所有 presets、單選 `engineering-common` 或單選
`problem-frame-author` 都不會自動帶入。與其他包共用時依 ID 排序保留既有選擇。
依安裝流程 derive／plan／apply／inspect；版本與 digest 以該成品 catalog／lock
為準。這次來源提供 `0.1.0`，不代表既有下載成品已有此包。

安裝後從 `.ai/core/knowledge/problem-frames/README.md` 按需閱讀；先經
`read_installed_resources` 驗證 lock、成員及 hash，再核對實際讀取位元組。
入口與每個 resource 都由 content metadata 列明，不借來源 checkout 補缺。
[方法與原始來源](../src/knowledge/problem-frames/method.md)及
[原創非同步案例](../src/knowledge/problem-frames/examples/dispatch-confirmation.md)
區別送出、等待、外部確認／拒絕，並示範外部保證改變時如何回到需求決定。

`requirement-author@0.2.12` 的 explore/draft/normalize 與 `spec-author@0.3.14`
的 draft/normalize 允許選讀此包。選包後的 `guidance.md` 會配置到各 skill 的
`references/knowledge/problem-frames/guidance.md`；驗證 index 後，可不新增
binding 地讀短導引及其指向的空 rule_ids 非規範 method/example。沿用既有
目標選擇與本次目的即可，不必每次重問採用或要求使用者點名 skill。
若已儲存 binding，仍遵守其中的 operation/path/mode 等限制。

也可使用現有 binding 明列需求草稿的參考範圍（放入 selection 的 bindings）：

```json
{
  "id": "problem-frames-requirements",
  "package": "problem-frames",
  "resources": ["member:examples/dispatch-confirmation.md", "member:method.md"],
  "use_as": "knowledge",
  "selector": {
    "capabilities": ["requirements"], "operations": ["draft"],
    "path_prefixes": ["."], "technology_profile": null,
    "file_types": ["markdown"], "execution_modes": ["local"]
  },
  "authorities": [], "required_rule_ids": [], "required_for_coverage": false
}
```

規格草稿可改 capability 為 `specification`，使用獨立 binding ID。這些都是
方法參考，沒有規範採用宣稱。未選包時仍可做一般需求／規格工作；明確要求
Problem Frames 方法覆蓋卻缺包時，列 unavailable。只選方法不提供正式 CBF
schema/checker；需要正式結構結果時另核對選配 author 與原有 snapshot 授權。
驗證規劃、語意審查與真實執行符合性仍各按 criteria/evidence 進行。
