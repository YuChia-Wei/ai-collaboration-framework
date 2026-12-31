# test-designer 使用說明

[英文原文](../../src/skills/test-designer/SKILL.md) · [繁中譯本](translations/test-designer.md)

[回 Skill 目錄](README.md) · [安裝](../installation.md) · [知識選配](../knowledge-packages.md)

套件版本為 `0.4.32`。操作名稱以實際安裝的 metadata 為準。

## 用途與操作

`design` 設計或明確修訂一般測試設計、GWT 情境或正式測試規格；`review` 只讀審查固定設計成果。可依需求使用決策表、狀態轉移、性質導向或 GWT 表述。

## 輸入與輸出

提供需求/規格/驗收或標記的觀察行為、範圍、慣例與格式；輸出可追溯情境、具體資料、可觀察斷言、測試層級、設定與缺口/交接。

## 何時用／界線

產品閱讀用的系統規格與行為情境（含獨立歷程）由 `spec-author` 編寫；
本 skill 負責工程驗證的風險、方法及獨立預期值，正式 Test Spec 依具體交接需要選用。
只驗一個拒絕條件時不強加成功案例。正式測試規格與一般測試設計由本 skill 統一負責，包含 fixture、oracle、層級與 automation handoff。需求、Story、模型與 spec 的行為例子仍由各作者負責，不因使用 GWT 就轉交。本 skill 不實作或執行測試，也不因產生 `.feature` 而選擇 runner。

## 用具體例子保留業務理由

以實例規格化（Specification by Example，SbE）或行為驅動開發（BDD）設計測試時，
挑一個業務人員能確認、做錯會造成實際影響的例子。保留情境的前提、動作、
可觀察結果及其理由。若只知道結果，先核對需求，別從程式反推業務規則。

例如「七件貨要出幾箱」和「整數除法如何進位」可能用到同一個算式。
前者要呈現出貨決定，後者只需檢查數學性質時可以採用 3A，仍須遵循專案既有要求。
參閱[.NET 的 GWT 與 3A 對照](../knowledge-packages.md)。設計交付給實作者時，
保留案例來源和每個結果的驗證依據，具名步驟由實作者撰寫。

## 歷程與既有測試規格

需要驗證累積效果時，比較直接注入終點與實際執行前置交易。以規則獨立重算
每步預期，說明真實受測邊界、觀察與未覆蓋互動；不要求所有案例走 UI。
正式 Test Spec 仍是選用；遷移保留 IDs、資料、環境、風險、失敗及 deferred cases，
重複規則可引用既有權威來源。實作後才連到真實 test ID、呼叫、斷言與執行狀態。
參閱[同一訂單的設計比較與舊規格遷移](../product-behavior-examples.md)。

如果要驗證取消後能再次預約，直接填入「可預約」的資料會跳過取消時釋放名額的行為。應從同一筆預約走過建立、取消與再次申請，依契約分別核對每步結果。涉及多份紀錄時，可按[歷程分析](../../src/skills/test-designer/references/history.md)追蹤前一步寫入的值與後一步的讀取假設。參閱[虛構訂閱示例](../product-behavior-subscription-example.md)。

依風險選讀[邊界與拒絕後的狀態](../../src/skills/test-designer/references/examples.md#boundary-and-replay)、[真實表單與延遲回應](../../src/skills/test-designer/references/examples.md#form-and-delayed-response)或[隔離復原、競爭與中斷](../../src/skills/test-designer/references/examples.md#isolated-recovery)。案例中的上限、編號與資料庫只適用於該例。採用範例不會取得執行測試或操作環境的權限。

## 範例請求

使用 `test-designer design`，根據『取消訂單』驗收條件寫 GWT 情境矩陣，逐條標註可觀察斷言與適當測試層級，不要寫測試程式。

## 知識

`design` 與 `review` 可分別選讀 `engineering-common`、`dotnet`、`testing` 和 `rust` 的適用資源。
先依問題選主題，再核對該操作的綁定。知道主題時可直接查閱。例如只綁定 `testing` 的 `member:e2e.md` 就能讀取該主題。索引頁有自己的讀取條件，無須先綁定首頁。未選套件時仍可用專案提供的規格和判準完成一般測試設計。

已有可用的產品例子時，直接沿用。要區分兩種規則解讀，可選讀 SbE。
團隊採用 BDD 時，再依問題選擇探索、情境表達或自動化指引。
需要撰寫或審查 Gherkin 語法時才查閱該主題。上述資源可以各自選用。

產品規則未決時，交付問題與暫定例子即可。保留 Story 作者的決策範圍。
正式測試規格由本 Skill 的 `design` 操作負責，方法知識不授予核准需求或實作的權限。

想確認案例能否攔截特定錯誤時，先描述錯誤如何影響可觀察結果、需要哪些前置資料，
再指定能判斷差異的斷言。參考[兩個變異驗證範例](../knowledge-packages.md#如何驗證測試判別力)。
測試設計可提出預測，執行紀錄才說明實際結果。

## 開始使用

先確認此 skill 已在專案的 runtime entries 中。向 agent 提供上面的操作、
實際範圍與輸入；範例 prompt 是自然語言請求，不是 shell 指令。
明確指定輸出位置及可寫範圍。使用 prefixed 安裝時，選單中的名稱可能是
`aicf-test-designer`；canonical package ID 仍為 `test-designer`。

此套件提供指令方法，不提供同名 CLI。Agent 依已安裝的 operation
reference 執行；若本次任務需要編輯或測試，使用專案已有且被授權的工具。

## 宣告的知識資源

一般任務可直接依專案規則進行。只有本次指定或專案要求使用下列知識時，才依[知識讀取程序](../../src/skills/test-designer/references/knowledge.md)核對安裝版本、操作與適用範圍。缺少必要條件時，指出哪些判斷無法完成，繼續可獨立進行的工作。

### common-test-design

`engineering-common@0.5.0`；操作：`design`、`review`。

- `engineering-rule-catalog`
- `member:bdd/README.md`
- `member:bdd/discovery.md`
- `member:bdd/formulation.md`
- `member:bdd/architecture-boundaries.md`
- `member:bdd/automation.md`
- `member:bdd/gherkin.md`
- `member:bdd/examples/library-renewal.feature`
- `member:bdd/examples/library-renewal.md`
- `member:bdd/examples/transactional-message.feature`
- `member:discovery/specification-by-example.md`
- `member:references/GWT-TEST-HANDOFF-CONTRACT.md`

只查語法時選讀 Gherkin 指引即可。要對照實際格式，可另以 `use_as: example` 綁定
[館藏續借](../../src/knowledge/engineering-common/bdd/examples/library-renewal.feature)或
[交易訊息](../../src/knowledge/engineering-common/bdd/examples/transactional-message.feature)範例。
以續借為例，第一個 `And` 延續 Given，描述預約狀態。第二個 `And` 延續 Then，
必須驗證到期日不變。`But` 也依前一步的角色處理。範例本身不提供執行證據。

### dotnet-test-design

`dotnet@0.3.16`；操作：`design`、`review`。

- `engineering-rule-catalog`
- `member:references/policy-rationale.md`
- `member:testing/gherkin-feature-storage.md`
- `member:testing/test-spec-guide.md`
- `member:testing/test-scenario-review.md`
- `member:testing/mutation-testing.md`
- `member:testing/test-standards.md`

各份 .NET 指引由所選 operation 與適用 binding 限定，保留 `dotnet-backend` technology profile。
共通 `bdd/architecture-boundaries.md` 可獨立選讀，也須符合自己的 binding；
讀到文件連結不會自動取得其他資源或套件的讀取資格。允許讀取不等於採用規則。

相容與遷移：目前 canonical package ID 是 `test-designer`；退役 ID 不提供 alias
或隱含 fallback。既有安裝依所選 catalog 與 lock 選取此能力，歷史記錄保留原始 ID。

### testing-test-design 與 rust-test-design

`testing@0.1.0` 的 `design` 與 `review` 可分別選用以下方法。GWT 步驟對照仍由 BDD 提供。

- `member:references/TEST-DESIGN-HANDOFF-CONTRACT.md` 保留一般案例、決策表與性質的判準。
- `member:references/mutation-testing.md` 分析測試能否區分指定錯誤。

可獨立選用 [testing](../testing.md) 的 E2E、資料、跨實作與效能指引，或 [rust](../rust.md) 的技術例子。`test-design` 的 `design` 和 `review` 各自受適用綁定限制。請分別記錄計畫、真實執行入口和仍缺少的證據。

## 權威參考

- [Skill 入口](../../src/skills/test-designer/SKILL.md)
- [版本、操作、依賴與 runtime metadata](../../src/skills/test-designer/skill-package.yaml)
- [references/design.md](../../src/skills/test-designer/references/design.md)
- [references/review.md](../../src/skills/test-designer/references/review.md)
- [依問題選讀測試知識](../../src/skills/test-designer/references/knowledge-topics.md)
- [測試案例與可驗證的範圍](../../src/skills/test-designer/references/examples.md)
- [Formal Test Spec outline](../../src/skills/test-designer/references/formal-test-template.md)

上述連結方便在來源庫核對；實際使用時應讀取已安裝套件中的相同資源。
