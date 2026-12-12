# test-designer 使用說明

[回 Skill 目錄](README.md) · [安裝](../installation.md) · [知識選配](../knowledge-packages.md)

套件版本：`0.4.26`。操作名稱以實際安裝的 metadata 為準。

## 用途與操作

`design` 設計或明確修訂一般測試設計、GWT 情境或正式測試規格；`review` 只讀審查固定設計成果。可依需求使用決策表、狀態轉移、性質導向或 GWT 表述。

## 輸入與輸出

提供需求/規格/驗收或標記的觀察行為、範圍、慣例與格式；輸出可追溯情境、具體資料、可觀察斷言、測試層級、設定與缺口/交接。

## 何時用／界線

產品閱讀用的系統規格與行為情境（含獨立歷程）由 `spec-author` 編寫；
本 skill 負責工程驗證的風險、方法及獨立預期值，正式 Test Spec 依具體交接需要選用。
只驗一個拒絕條件時不強加成功案例。正式測試規格與一般測試設計由本 skill 統一負責，包含 fixture、oracle、層級與 automation handoff。需求、Story、模型與 spec 的行為例子仍由各作者負責，不因使用 GWT 就轉交。本 skill 不實作或執行測試，也不因產生 `.feature` 而選擇 runner。

## 歷程與既有測試規格

需要驗證累積效果時，比較直接注入終點與實際執行前置交易。以規則獨立重算
每步預期，說明真實受測邊界、觀察與未覆蓋互動；不要求所有案例走 UI。
正式 Test Spec 仍是選用；遷移保留 IDs、資料、環境、風險、失敗及 deferred cases，
重複規則可引用既有權威來源。實作後才連到真實 test ID、呼叫、斷言與執行狀態。
參閱[同一訂單的設計比較與舊規格遷移](../product-behavior-examples.md)。

多份紀錄的歷程可用writer/reader pairing：盤點每步留下的值（含暫存／缺值）及
後步讀取假設，優先驗違反假設的配對，沿用step／record IDs；預期取自獨立契約。
參閱[虛構訂閱示例](../product-behavior-subscription-example.md)，設計不代表已執行。

## 範例請求

使用 `test-designer design`，根據『取消訂單』驗收條件寫 GWT 情境矩陣，逐條標註可觀察斷言與適當測試層級，不要寫測試程式。

## 知識

可選兩個 binding：`engineering-common@0.4.5`（`design`,`review`，依當前 allowlist 選讀）與 `dotnet@0.3.11`（依當前 allowlist 選讀）。缺失只會使這些專門準則不可用，通用情境設計仍可完成。

需要釐清規則、例子與未決問題時，選讀 BDD 方法；明確要求 Gherkin 輸出或
審查時，才選讀 Gherkin 表述指引。只探索需求可先交付問題與暫定例子，
不必強制產生 `.feature`、驗收通過聲明或完整作者流程。Story 保持其作者責任，正式測試規格由本 skill 的 design 操作負責，方法知識不授予核准需求或實作的權限。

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

以下宣告皆為 optional allowlist；不是每次必讀清單。未選、缺少或無法驗證時，揭露 coverage unavailable。

### common-test-design

`engineering-common@0.4.5`；操作：`design`、`review`。

- `member:references/mutation-testing.md`
- `engineering-rule-catalog`
- `member:bdd/README.md`
- `member:bdd/discovery.md`
- `member:bdd/formulation.md`
- `member:bdd/architecture-boundaries.md`
- `member:bdd/automation.md`
- `member:bdd/gherkin.md`
- `member:bdd/examples/library-renewal.md`
- `member:references/TEST-DESIGN-HANDOFF-CONTRACT.md`
- `member:references/GWT-TEST-HANDOFF-CONTRACT.md`

### dotnet-test-design

`dotnet@0.3.11`；操作：`design`、`review`。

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

## 權威參考

- [Skill 入口](../../src/skills/test-designer/SKILL.md)
- [版本、操作、依賴與 runtime metadata](../../src/skills/test-designer/skill-package.yaml)
- [references/design.md](../../src/skills/test-designer/references/design.md)
- [references/review.md](../../src/skills/test-designer/references/review.md)
- [Design installed-resource protocol](../../src/skills/test-designer/references/design.md#selected-installed-knowledge-for-design)
- [Review installed-resource protocol](../../src/skills/test-designer/references/review.md#selected-installed-knowledge-for-review)
- [Formal Test Spec outline](../../src/skills/test-designer/references/formal-test-template.md)

上述連結方便在來源庫核對；實際使用時應讀取已安裝套件中的相同資源。
