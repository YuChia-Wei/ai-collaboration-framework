# code-implementer 使用說明

[英文原文](../../src/skills/code-implementer/SKILL.md) · [繁中譯本](translations/code-implementer.md) · [技能目錄](README.md) · [從舊版升級](../installation.md#改用-code-implementer)

目前來源提供 `code-implementer@0.1.0`。請先核對安裝版本。選單可能顯示
`aicf-code-implementer`，套件 ID 仍是 `code-implementer`。

## 從想完成的修改開始

使用 `implement` 時，說明預期行為、要保留的契約、可修改的範圍、驗收案例及驗證命令。
這是一個指令型技能。代理會用專案獲准的編輯與測試工具，先讀現況與相依，再判斷影響。

| 可以這樣說 | 實作時如何判斷 |
| --- | --- |
| 把私有方法 `FormatAmount` 改名，更新所有直接呼叫點並確認輸出不變。 | 多個檔案也能是局部操作。查找引用、檢查診斷、變更和重驗都在同一項工作內完成。 |
| 依 AC-3 讓已撤回的報價只能在歷史紀錄中查詢。 | 核對可見性、讀取來源與投影時效，依[查詢](../../src/skills/code-implementer/references/modes/query.md)處理。 |
| 依已接受的容量規則建立預約，保留既有交易邊界。 | 用[命令](../../src/skills/code-implementer/references/modes/command.md)核對狀態、失敗與外部效果。若交付的是收到預約事件後更新投影，走[事件反應](../../src/skills/code-implementer/references/modes/reactor.md)。 |
| 依案例 E-01 和 E-02 寫測試，只動測試專案，列出各自的實際呼叫和斷言。 | 以[一般模式](../../src/skills/code-implementer/references/modes/generic.md)承接[測試交接](../../src/skills/code-implementer/references/test-handoff.md)。既有案例的判準與 ID 保留。 |

若改名途中發現名稱也用在公開事件，先確認影響哪些消費者。原授權與既定相容性決策涵蓋時，
同一技能接著協調修改並補足驗證。若只獲准改私有符號，就保留事件名稱，回報待決部分。
[修正審查發現](../../src/skills/code-implementer/references/remediation.md)時，分開確認缺陷證據、預期行為和修改權限。
原因仍不明時先診斷。只需要測試設計時請用 [test-designer](test-designer.md)。

## 依需要讀取知識

一般實作可獨立使用。[操作方法](../../src/skills/code-implementer/references/implement.md)以 `local-change`
查局部工作的資源，以 `implementation` 查需協調的工作。範圍改變時重查，兩種綁定各有適用範圍。
依[套件宣告](../../src/skills/code-implementer/skill-package.yaml)與[已安裝資源的讀取方式](../../src/skills/code-implementer/references/knowledge.md)
核對版本、操作、檔案、技術與權限。只讀本次需要的內容。

| 本次範圍 | 選讀的 `knowledge_consumption` | 限制 |
| --- | --- | --- |
| 局部 | `common-local-change`、`dotnet-local-change`、`testing-local-change` | 可依綁定選讀變異測試方法。兩份交接契約僅供協調實作。 |
| 協調 | `common-implementation`、`dotnet-implementation`、`testing-implementation` | `testing` 提供一般測試交接及變異測試，`engineering-common` 提供 BDD 自動化與 GWT 步驟交接，`dotnet` 提供技術規範。 |
| 兩種範圍皆可 | `rust-implementation` | [Rust](../rust.md) 獨立選用，按目前能力及技術條件核對。 |

同一個套件有兩列時，依當前範圍選一列。改為協調實作時重查 `implementation` 是否適用。
目前安裝引擎列出可用資源和已存綁定，實際任務的範圍由技能依專案規則判斷。
兩種範圍都可按需讀取 [Testing](../testing.md) 的歷程與資料指引。一般交接和變異測試方法
都需要適用的綁定，條件相同時可合用一筆，詳見[升級對照](../installation.md#測試資源的綁定遷移)。

選用套件後，只有符合條件的精簡導覽會隨技能安裝。導覽與一般範例不能採納專案規範、安裝工具或擴大權限。詳見[知識選配](../knowledge-packages.md)。

## 交接哪些測試

要把業務例子接到真正的檢查時，協調實作可以選讀 `member:bdd/automation.md`。
要逐步核對 Given、When 和各個結果時，選讀 `member:references/GWT-TEST-HANDOFF-CONTRACT.md`。
各資源須符合 `implementation` 能力和 `implement` 操作的綁定。現有設計完整時可直接使用。

只交付測試時，一律走一般模式。即使案例測的是一個命令，也不用重新設計命令。
若是改功能並補測試，測試跟著該功能的範圍和模式走。局部修正可直接使用技能內的[交接方法](../../src/skills/code-implementer/references/test-handoff.md)。

保留設計者選用的格式。決策表要對得回每列的條件和結果，性質測試要保留輸入範圍、
前提和獨立判準，Given／When／Then 要逐一對照動作和預期結果。已有完整設計即可實作。
只有專案或任務指定使用套件知識時，才依適用綁定選讀相應契約。

## 核對交付

回報實際範圍與理由、變更檔案與相容性、案例對應、執行命令、結果及缺口。
例如修改事件欄位後要驗證發送與接收。容量規則、輸入、斷言、相依和環境都沒變時，可說明先前容量測試仍適用的理由。
需要選測試層級、TDD 或獲授權的變異測試時，再讀[測試指引](../../src/skills/code-implementer/references/testing.md)。
落實修改不包含獨立審查、提交或發布。
