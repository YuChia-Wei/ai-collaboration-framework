# code-reviewer 使用說明

[英文原文](../../src/skills/code-reviewer/SKILL.md) · [繁中譯本](translations/code-reviewer.md)

[回 Skill 目錄](README.md) · [安裝](../installation.md) · [知識選配](../knowledge-packages.md)

套件版本為 `0.2.32`。操作名稱以實際安裝的 metadata 為準。

## 用途與操作

`review` 對指定程式、diff 或具體實作指引產生可行動缺陷 findings。

## 輸入與輸出

提供 subject、範圍、預期行為、目標規則和可讀證據；輸出位置、觸發條件、影響、證據、不確定性，以及覆蓋/未執行檢查。

## 何時用／界線

審查維持唯讀。調查已觀察到的症狀時用診斷，架構或情境審查各有專用技能。

解讀專案提供的分析器結果時，先對照受檢版本、有效設定與實際診斷。
未選用時直接檢查程式與契約。狀態不明或結果過期時，只補查影響判斷的證據。
若要求 AICF 的 .NET 專門審查，另須核對本次操作的知識綁定。
可參考 [ArchPrecept 的關帳時間案例](../archprecept.md#接手既有專案時先看哪裡)。

領域行為的有界檢查清單涵蓋指令自行驗證、Root／子 Entity 的規則歸屬、拒絕時
狀態與事件保持不變、時間由應用層取得並傳值、狀態表完整性與專用還原入口。
依目標已接受規則判斷，不會因方法名稱、analyzer 或初始化語法就推定安全；
專門規則覆蓋仍依選定 knowledge／binding 驗證。

跨步保證可協助判斷觸發是否被排除，但須引用保證ID、已接受契約及涵蓋實際入口／
路徑／版本的落實證據。固定revision下，每條涵蓋入口的guard與作用點附`path:line`，
證明guard必經、先於作用且條件吻合，可作有界靜態排除；執行驗證需另有觀察。
政策、僅前端或缺owner接受的推論不足；範圍排除不等於runtime
不可能。保留其他入口的可達缺陷，僅在有實質意義時記剩餘防禦缺口，不自動降severity。

## 範例請求

使用 `code-reviewer review`，審查此 commit 的付款重試路徑，依提供的冪等契約找可重現 defect；不要改碼，不要把靜態閱讀稱為執行驗證。

## 知識

可選 `engineering-common@0.4.6`（依當前 allowlist 選讀）與 `dotnet@0.3.15`（依當前 allowlist 選讀）審查 binding；未裝時不可宣稱有那些專門覆蓋。

## 開始使用

先確認此 skill 已在專案的 runtime entries 中。向 agent 提供上面的操作、
實際範圍與輸入；範例 prompt 是自然語言請求，不是 shell 指令。
明確指定輸出位置及可寫範圍。使用 prefixed 安裝時，選單中的名稱可能是
`aicf-code-reviewer`；canonical package ID 仍為 `code-reviewer`。

此套件提供指令方法，不提供同名 CLI。Agent 依已安裝的 operation
reference 執行；若本次任務需要編輯或測試，使用專案已有且被授權的工具。

## 宣告的知識資源

一般任務可直接依專案規則進行。只有本次指定或專案要求使用下列知識時，才依[知識讀取程序](../../src/skills/code-reviewer/references/knowledge.md)核對安裝版本、操作與適用範圍。缺少必要條件時，指出哪些判斷無法完成，繼續可獨立進行的工作。

### common-review

`engineering-common@0.4.6`；操作：`review`。

- `member:references/mutation-testing.md`
- `engineering-rule-catalog`

### dotnet-review

`dotnet@0.3.15`；操作：`review`。

- `engineering-rule-catalog`
- `member:application-types/web-api/controller-standards.md`
- `member:architecture/ddd-cqrs/aggregate-standards.md`
- `member:architecture/ddd-cqrs/building-blocks-reconstruction.md`
- `member:architecture/ddd-cqrs/reactor-standards.md`
- `member:architecture/ddd-cqrs/usecase-standards.md`
- `member:core/csharp-conventions.md`
- `member:core/design-by-contract.md`
- `member:integration/messaging/transactional-messaging-standards.md`
- `member:integration/persistence/archive-standards.md`
- `member:integration/persistence/mapper-standards.md`
- `member:integration/persistence/projection-standards.md`
- `member:integration/persistence/repository-standards.md`
- `member:references/policy-rationale.md`
- `member:references/review-routing.yaml`
- `member:testing/test-scenario-review.md`
- `member:testing/mutation-testing.md`
- `member:testing/test-standards.md`

依目標已採用的技術與本次操作選讀；允許讀取不代表採用規則，連結不擴大 allowlist。

## 權威參考

- [Skill 入口](../../src/skills/code-reviewer/SKILL.md)
- [版本、操作、依賴與 runtime metadata](../../src/skills/code-reviewer/skill-package.yaml)
- [references/review.md](../../src/skills/code-reviewer/references/review.md)

上述連結方便在來源庫核對；實際使用時應讀取已安裝套件中的相同資源。
