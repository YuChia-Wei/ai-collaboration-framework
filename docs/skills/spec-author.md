# spec-author 使用說明

[英文原文](../../src/skills/spec-author/SKILL.md) · [繁中譯本](translations/spec-author.md)

[回 Skill 目錄](README.md) · [安裝](../installation.md) · [知識選配](../knowledge-packages.md)

來源套件版本：`0.3.15`。實際操作與版本以已安裝 metadata 為準。

## 用途與操作

以 `draft` 或 `normalize` 直接選擇兩個編寫目標：System Specification（系統規格）
保存有界範圍的一般契約、資料語意、不變量與拒絕效果；Behavior Scenarios（行為情境）
保存有來源的正常／拒絕歷程，包含事件驅動流程。系統規格可選 production/use-case、
entity/value-object、adapter/interface 的適用章節，情境也可以是完整的獨立交付。
預設以產品行為說明書作人類閱讀入口，按業務流程連回兩者；短情境可內嵌，無須重複檔案。
已有完整設計時直接引用，不要求重新執行 designer。

## 輸入與輸出

提供有界 subject、來源需求與版本、已接受設計及其決策狀態、適用目標規則、
選定 schema／版本、格式與目的地。輸出保留來源 identities、決策、invariants、
可觀察驗收結果、開放問題與實際交付位置的系統規格。

缺少設計決策時，可以依明確請求提供 provisional draft，保留未知及其影響；
不得自行決定 aggregate ownership、技術機制或失敗政策並冒稱已接受。
`normalize` 保留語意、IDs、例外、來源、核准狀態與未決問題，語意變更需另行指出。

## 責任界線

正式 test specification、測試案例矩陣、fixtures／oracle 與 assertion 設計由 `test-designer` 負責。
系統契約可以包含 GWT 或其他可觀察例子；格式本身不轉移 authoring owner。
系統規格仍須保留可觀察 acceptance，並在有需要時引用已存在的測試設計與 IDs；
責任轉移不代表刪除系統可驗證性。

若使用者明確指定本 skill，卻要求測試設計等不同產物，先釐清這個有界衝突，
不可私自換 route。沒有強制 requirement → designer → spec → test pipeline。
模板是普通文字指引，不是 schema；目標專案選定的格式與存放位置優先。
本 skill 不代替領域或架構決策、不實作、不跑測試，也不宣告驗收或合規通過。

## 跨功能情境與規則維護

一般規則、不變量及拒絕結果保留在系統契約；情境可直接內嵌，串起同一物件的
前後值、既有紀錄、下一步條件與規則 ID。草案例子與已確認行為須有不同狀態；
例子揭露未知政策時交給規則 owner 決定，已接受情境可直接重用。
accepted 表示 owner 已接受該主張；observed 是有版本／操作／環境／結果的執行觀察，
靜態程式推論另記 inferred-from-code。預期與現況分表連回 step ID，可相符或衝突；
缺少獨立行為依據時預期保持未決。大綱另有選用流程索引，可直接連結既有文件。
目標專案指定可改規則、情境、設計及結果的人；作者操作不授予核准權。
具體例子也可揭露需求；目標權威允許時，已接受例子確立該個案，不推論所有情形。
規則與情境衝突時保留兩方主張、IDs、確認狀態與指定決策 owner。
參閱[通用編寫指南](../product-behavior-manual.md)與
[訂單產品行為說明書與最小遷移](../product-behavior-examples.md)。

大綱可選填跨步保證、多份紀錄、Step map與問題處置／重查點；保留既有接受狀態及
證據依據兩軸，版本變動只重查受影響步驟。參閱[虛構訂閱示例](../product-behavior-subscription-example.md)。

## 範例請求

使用 `spec-author draft`，依需求 R1 與已接受的取消設計 D1 撰寫取消訂單的
production specification，保留其 ownership、invariants、輸入、輸出與可觀察
失敗結果；引用已有測試設計 T1，未決退款政策保持未決，不重新設計 D1。

另一個可直接使用的請求：使用 `spec-author draft` 整理已接受的取消受理／完成事件
歷程，保留同一訂單及取消 ID、每步保留量、原單據、下一步守衛及來源狀態；
未定的重複事件政策列給決策 owner，直接交付行為情境，不先另寫 production spec。

## 知識與開始使用

可明選 `problem-frames@0.1.0` 作為非規範方法參考；不會自動安裝，缺少時
普通工作仍可進行，所要求的方法覆蓋須揭露為 unavailable。見[選配與讀取](../knowledge-packages.md#明選-problem-frames-方法)。

本 skill 使用 metadata 4，optional engineering-common@0.5.0 可供 draft/normalize
選讀 [SbE](../testing.md#從例子到測試判準)、BDD formulation、DDD discovery/tactical 與 authoring boundary。這些方法只幫助
表達已接受模型，不授權新 aggregate、交易或業務決策。缺少時揭露 unavailable，
依 [knowledge protocol](../../src/skills/spec-author/references/knowledge.md) 驗證安裝資源。
先確認已安裝 runtime entry，提供操作、範圍、來源及可寫目的地。
範例是自然語言請求，不是 shell 指令；prefixed 名稱可能是 `aicf-spec-author`，
canonical package ID 仍為 `spec-author`。本套件提供指令方法，沒有同名 CLI。
需要工具時沿用目標專案已授權的能力。

## 宣告的知識資源

以下為 optional allowlist，依本操作的 installed-resource protocol 選讀，並保留既有
binding 的 selector 限制。明選 Problem Frames 導引可依該 protocol 使用免新增 binding
的導覽路徑；連結仍不擴大 allowlist。

### common-specification

`engineering-common@0.5.0`；操作：`draft`、`normalize`。

- `member:bdd/formulation.md`
- `member:ddd/domain-discovery.md`
- `member:ddd/tactical-design.md`
- `member:discovery/specification-by-example.md`
- `member:references/AUTHORING-BOUNDARY-CONTRACT.md`

### problem-frames-method

`problem-frames@0.1.0`；操作：`draft`、`normalize`。

- `member:examples/dispatch-confirmation.md`
- `member:guidance.md`
- `member:method.md`

## 權威參考

- [Skill 入口](../../src/skills/spec-author/SKILL.md)
- [版本、操作及依賴 metadata](../../src/skills/spec-author/skill-package.yaml)
- [Authoring method](../../src/skills/spec-author/references/authoring.md)
- [Installed knowledge protocol](../../src/skills/spec-author/references/knowledge.md)
- [Behavior Scenarios outline](../../src/skills/spec-author/references/behavior-scenarios-template.md)
- [Production template](../../src/skills/spec-author/references/production-template.md)
- [Entity template](../../src/skills/spec-author/references/entity-template.md)
- [Adapter template](../../src/skills/spec-author/references/adapter-template.md)
- [Presentation guide](../../src/skills/spec-author/references/spec-guide.md)
- [Organization guide](../../src/skills/spec-author/references/spec-organization-guide.md)

連結供來源庫核對；實際操作讀取已安裝資源。正式測試模板的搬移由其工作負責者處理。
