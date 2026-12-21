# slice-implementer 使用說明

[英文原文](../../src/skills/slice-implementer/SKILL.md) · [繁中譯本](translations/slice-implementer.md)

[回 Skill 目錄](README.md) · [安裝](../installation.md) · [知識選配](../knowledge-packages.md)

套件版本為 `0.2.31`。操作名稱以實際安裝的 metadata 為準。

## 用途與操作

`implement` 一個已授權行為、協調重構或具體測試 slice；主模式必須剛好選 `command`、`query`、`reactor`、`generic` 之一，`remediation` 只是 overlay。

## 輸入與輸出

提供目標、意圖/驗收/非目標、既有授權、架構、技術、可寫路徑、驗證命令，測試時附情境；輸出實作、實際 touched files、驗證、延後工作、情境到斷言 mapping 和 finding disposition。

## 何時用／界線

適合協調行為或公開合約改動；單一局部技術操作可留給 local-change。需要授權 editor，不能自行選技術或把 finding 當權限。

## 範例請求

使用 `slice-implementer implement`，以 command mode 實作『建立預約』行為和已選 GWT 情境測試；範圍限於 application、domain、immediate tests，沿用已接受的 outbox 決策；如發現尚未決定的交易邊界，先回報該阻塞。

## 知識

可選 `engineering-common@0.4.6`（依當前 allowlist 選讀）與 `dotnet@0.3.15`（依當前 allowlist 選讀）binding；未裝時 generic/common slice 仍能執行，但不能自稱 .NET 專門設計/交易/測試涵蓋。

## 交接後要驗證什麼

以建立預約為例，若只改了事件欄位對應，重驗實際送出的事件與接收端能否正確解讀。若容量規則、輸入資料、斷言、相依與相關環境都沒變，可引用先前的容量測試結果，說明它仍適用的原因。容量測試無法證明事件已送達。

同一切片內的修改無須按方法逐一交接。使用者指定的檢查與專案要求的驗收仍須完成。需要選擇測試層級、採用 TDD 或進行已授權的變異測試時，再查閱[測試指引](../../src/skills/slice-implementer/references/testing.md)。

## 開始使用

先確認此 skill 已在專案的 runtime entries 中。向 agent 提供上面的操作、
實際範圍與輸入；範例 prompt 是自然語言請求，不是 shell 指令。
明確指定輸出位置及可寫範圍。使用 prefixed 安裝時，選單中的名稱可能是
`aicf-slice-implementer`；canonical package ID 仍為 `slice-implementer`。

此套件提供指令方法，不提供同名 CLI。Agent 依已安裝的 operation
reference 執行；若本次任務需要編輯或測試，使用專案已有且被授權的工具。

## 宣告的知識資源

同一切片跨專案時，分別確認各專案實際生效的檢查。
沿用已核對且仍有效的輸入。已選定的必要檢查可直接執行，需要選擇測試方法時再看測試指引。
分析器的判斷範圍可參考 [ArchPrecept 的例子](../archprecept.md#接手既有專案時先看哪裡)。
只有任務指定或專案要求使用下列知識時，才依[知識讀取程序](../../src/skills/slice-implementer/references/knowledge.md)核對安裝版本、資源、操作與適用範圍。
缺少必要依據時，說明受影響的判斷，繼續可獨立進行的工作。

### common-implementation

`engineering-common@0.4.6`；操作：`implement`。

- `member:references/mutation-testing.md`
- `engineering-rule-catalog`
- `member:references/GWT-TEST-HANDOFF-CONTRACT.md`
- `member:references/TEST-DESIGN-HANDOFF-CONTRACT.md`

### dotnet-implementation

`dotnet@0.3.15`；操作：`implement`。

- `engineering-rule-catalog`
- `member:application-types/web-api/controller-standards.md`
- `member:architecture/ddd-cqrs/aggregate-standards.md`
- `member:architecture/ddd-cqrs/usecase-standards.md`
- `member:core/design-by-contract.md`
- `member:integration/messaging/transactional-messaging-standards.md`
- `member:integration/persistence/repository-standards.md`
- `member:references/policy-rationale.md`
- `member:testing/mutation-testing.md`
- `member:testing/test-standards.md`
- `member:tooling/development-tools.md`
- `member:tooling/generation/README.md`
- `member:tooling/implementation-guidance.md`

依目標已採用的技術與本次操作選讀；允許讀取不代表採用規則，連結不擴大 allowlist。

通用 skill 入口與操作方法保持技術中立。只有選用 `dotnet` 知識套件時，共用 skill 的 `references/knowledge/dotnet/tooling/` 才放入該套件的 `implementation-guidance.md` 參考檔，引導按需讀取開發及 generation 指引；取消選用並透過既有更新流程套用後，相應參考檔會移除，`SKILL.md` 與 Codex／Claude 入口主文保持相同。選用不等於採用規約或安裝工具，實際讀取仍遵守 installed-resource protocol。

## 權威參考

- [Skill 入口](../../src/skills/slice-implementer/SKILL.md)
- [版本、操作、依賴與 runtime metadata](../../src/skills/slice-implementer/skill-package.yaml)
- [references/implement.md](../../src/skills/slice-implementer/references/implement.md)
- [references/modes/command.md](../../src/skills/slice-implementer/references/modes/command.md)
- [references/modes/query.md](../../src/skills/slice-implementer/references/modes/query.md)
- [references/modes/reactor.md](../../src/skills/slice-implementer/references/modes/reactor.md)
- [references/modes/generic.md](../../src/skills/slice-implementer/references/modes/generic.md)
- [references/test-handoff.md](../../src/skills/slice-implementer/references/test-handoff.md)
- [references/remediation.md](../../src/skills/slice-implementer/references/remediation.md)

上述連結方便在來源庫核對；實際使用時應讀取已安裝套件中的相同資源。

明確選擇程式碼產生時，可按需讀取 generation 指引，使用原生模板或 snippet 工具。先 inspect 適用位置與參數，再將 render 的文字插入已檢查的脈絡；展開不等於語意整合或通過編譯。
