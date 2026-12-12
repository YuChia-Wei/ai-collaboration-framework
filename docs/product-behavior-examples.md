# 產品行為說明書：同一張訂單的歷程

[回使用手冊](README.md) · [通用編寫指南](product-behavior-manual.md) · [spec-author](skills/spec-author.md) · [test-designer](skills/test-designer.md)

這份範例讓產品、開發與測試共同回答：「現在還能出幾件，依據什麼？」
訂單部分是合成教材，沒有對應的商務產品實作或執行結果。
以下 R、S、D 是本文件的局部 ID，不冒充真實產品需求或測試 ID。
目標專案可把情境直接放進既有規格；產品行為說明書是預設的人類閱讀視角，名稱及檔案粒度由目標決定。

## 一、先辨認內容的權威

| 內容 | 讀者、來源與狀態 | 可維護內容與允許變更者 |
| --- | --- | --- |
| 一般規則與契約 | 產品、開發、測試；目標已接受需求、領域決策與系統規格；包含不變量及拒絕結果 | 目標指定的規則 owner 接受語意變更，獲授權的作者修改原權威來源 |
| 探索例子 | 共同釐清政策；SBE 可用敘述、表格或 GWT；仍是提問／假設 | 獲授權作者可整理問題，不能把例子中的猜測升為已接受規則 |
| 已確認跨功能情境 | 共同閱讀一筆物件的演變；由已接受規則或目標權威允許的已接受個案支持，保留來源／狀態 | 目標指定情境維護者更新例子及引用；變更預期須處理其權威來源；個案不自動推論為通則 |
| 測試設計 | 開發、測試；依已確認規則與風險選邊界、資料、獨立預期值與觀察 | 獲授權 test-designer 維護驗證設計；不能替產品更改正確答案 |
| 實際結果 | 實作者、測試與驗收者；固定程式、環境、命令與原始結果 | 執行者記錄觀察，保留失敗、未執行、假設；驗收者依目標政策判定接受 |

契約說明所有適用條件下應成立的行為；例子只展示選定條件，不能窮盡或取代規則。
目標權威允許時，已接受例子可以先確立該個案；若與一般規則衝突，保留雙方主張
及確認狀態，交由指定決策 owner 裁定，文字形式不自動決定優先權。
Gherkin 是選用的表達方式，`.feature`、GWT 文字及綠色報表都不自動證明真實操作已被檢查。
「目前程式這樣做」是觀察；若與已接受規則衝突，應保留衝突，不能改預期來消除失敗。

## 二、可重算的訂單契約

**本教材來源：** [#645 固定示例](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/645)。
R1–R4 在本教材內作為確認前提，未被任何真實產品採用。只在每筆交易**已完成**後觀察。
單品項、同一張訂單 O；「可出貨」不是倉庫自由庫存，也不是顯示狀態名稱。

| 局部規則 ID | 本教材的一般規則 | 不變量／拒絕效果 |
| --- | --- | --- |
| R1 | Q 為訂購量；建立訂單時全數保留，初始 S=C=0、R=A=Q | Q=S+C+R，且可出貨 A=Q−S−C=R；本例沒有額外缺貨或其他保留變動 |
| R2 | 對未出部分出貨正整數 n，須 n≤A；成功令 S 加 n、R 減 n | Q、C 不變；新增對應成功出貨紀錄，保留先前成功紀錄 |
| R3 | 取消未出部分正整數 n，須 n≤A；成功令 C 加 n、R 減 n，釋放 n 件保留 | Q、S 不變；取消不抹除先前出貨紀錄；釋放是減少保留，不能算作已出貨 |
| R4 | 請求出貨 n>A 時拒絕 | Q、S、C、R、A 不變，原成功出貨紀錄保留，不新增成功出貨紀錄 |

R1 的等式限定本例完成交易時點；不能無來源地套到途中或真實產品。
稽核、退貨、付款、退款與併發／重試政策均未指定，不從「拒絕」推論完全沒有任何紀錄。

## 三、S1：同一張 O 的具體歷程

數值順序固定為 **(訂購 Q／累計出貨 S／累計取消 C／仍保留 R／可出貨 A)**。
H1、H2 是教材局部名稱，表示成功出貨紀錄，不指定真實單據格式、編號或儲存技術。
表格每列的前值都接到上一列的後值。

| 步驟／規則 | 操作前 Q/S/C/R/A | 操作 | 完成後 Q/S/C/R/A | 完成後成功出貨紀錄 | 下一筆可行條件與分支 |
| --- | --- | --- | --- | --- | --- |
| S1.0 / R1 | 尚未建立 | 建立 O，訂購並保留 10 | 10/0/0/10/10 | 無 | 可出 1…10；本路徑選 4 |
| S1.1 / R2 | 10/0/0/10/10 | 出貨 4 | 10/4/0/6/6 | H1：4 | 可再出 1…6；或依 R3 取消未出部分；本路徑取消 2 |
| S1.2 / R3 | 10/4/0/6/6 | 取消 2，釋放保留 2 | 10/4/2/4/4 | H1：4 保留 | 可再出 1…4；本路徑選 3 |
| S1.3 / R2 | 10/4/2/4/4 | 再出貨 3 | 10/7/2/1/1 | H1：4、H2：3 | 出 1 仍可；出 2 超量，走下一列拒絕分支 |
| S1.4 / R4 | 10/7/2/1/1 | 要求出貨 2，被拒絕 | 10/7/2/1/1 | H1、H2 原值保留；無新增成功出貨紀錄 | 仍僅可出 1；本例不繼續執行 |

可以逐列重算：S1.2 的 A=10−4−2=4、R=6−2=4；S1.3 的 A=10−7−2=1。
S1.4 不把要求的 2 算進累計，也不能回滾 H1、H2。S1.3 所述「可出 1」是依規則推導的
允許分支，沒有在本路徑執行另一筆出貨。

若畫面把 S1.1、S1.2、S1.3 都顯示成「部分出貨」，其 A 仍分別為 6、4、1。
這個標籤是閱讀示意，並未制定產品 enum；下一筆交易依量與守衛判斷，不能只看標籤。

本表全是**期待值**。教材沒有執行產品、沒有程式斷言、沒有測得 H1/H2；算式核對只能證明表內一致。

## 四、相同案例的兩種測試設計

各種測試設計只能支持其實際觀察到的主張。
以下 D1、D2、D3 是設計，均未實作／未執行；目標專案才決定可用設施與真實 test ID。

| 設計 ID | 真實受測對象、setup 與操作 | 獨立預期與觀察／斷言 | 可支持與不能支持的結論 |
| --- | --- | --- | --- |
| D1 → R4 / S1.4 | 直接建立符合規則的 10/7/2/1/1 狀態及 H1/H2，再對真實出貨行為要求 2 | 由 R1/R4 算得 A=1；檢查拒絕、五個量與 H1/H2 不變、無新增成功紀錄 | 驗證該狀態的超量守衛與拒絕效果；沒走過建立、出貨、取消，不能證明它們形成正確終點 |
| D2 → R1–R4 / S1.0–S1.4 | 從建立 O 開始，對同一物件依序出 4、取消 2、出 3、要求 2；保留各步完成後觀察 | 依表中固定值與 R1–R4，每步斷言量與累積紀錄；最後拒絕且不新增成功紀錄 | 覆蓋此邊界內真實累積變化與拒絕；若 repository/publication 是替身，不能宣稱真實儲存或訊息系統已整合 |
| D3 → R2/R4 | 直接準備 A=1 的合法單一狀態，分開驗證出 1 與要求 2 | R2 的邊界 1 可成功，R4 的 2 拒絕；成功與拒絕各自的量／效果須完整觀察 | 隔離邊界規則已足夠；不能代替 D2 的前置交易主張，也不能從兩例推論所有歷程 |

**可掩蓋的錯：** 假設取消正確增加 C，卻漏減 R。D1 直接注入 R=1，完全跳過該錯誤。
D2 在 S1.2 檢查 R 時會看到 6 而不是 4；就算下次出貨只看 A=Q−S−C、後續出貨仍被
正確接受，也不能漏掉這個保留量錯誤。這是假想故障說明，沒有聲稱產品真的有這個 bug。
獨立預期來自本文件的算式和明確固定值，不能呼叫受測產品的計算函式來決定正確答案。

選邊界要問真正的風險在哪：若規則與累積變化都由一個物件承擔，從該真實物件執行序列
可驗證轉移；若主張包含跨操作重新載入、保存或發布，則最小足夠邊界須包含其真實路徑，
並明示哪些外部互動受控。需要證明真實 adapter 才加相應整合；沒有理由要求每案走 UI。
優先選共用資料、次序會改結果、以及有已指定部分失敗效果的歷程，避免任意排列所有操作。

若目標是非同步流程，要另行取得規則：受理時能看到什麼、等待時允許什麼操作、何種訊號
代表完成、逾時後哪些結果仍未知。測試先區分受理／有界等待／確認完成，再斷言各時點；
收到受理回應不代表已完成出貨或釋放。本例僅列已完成交易，不替目標發明非同步政策。

## 五、把設計接到真實證據

沿用既有 [GWT 交接契約](../src/knowledge/engineering-common/references/GWT-TEST-HANDOFF-CONTRACT.md)
或 [一般測試交接](../src/knowledge/engineering-common/references/TEST-DESIGN-HANDOFF-CONTRACT.md)。
不需新增 pipeline、記錄種類或 CBF。這些來源連結供讀者核對，實際操作依安裝 allowlist 讀取資源。

| 規則／場景／步驟 | 設計 | 真實 test ID、操作與斷言位置 | 結果及限制 |
| --- | --- | --- | --- |
| R3 / S1.2 | D2 的取消與 R 觀察 | 未實作，沒有真實 test ID | 未執行；表中的 4 是期待，不是實測 |
| R4 / S1.4 | D1、D2 的超量拒絕與紀錄保存 | 未實作，沒有真實 test ID | 未執行；H1/H2 是教材名稱 |

### 已執行的獨立對照：CT-005 pending batch

這筆真實證據與合成訂單 S1 分開。固定提交
`63be4454ab8bee1503b2b7198f0d18d3c33bb88c` 的測試
[`PendingBatchSurvivesRejectedOrUnconfirmedAppendAndClearsOnConfirmation`](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/63be4454ab8bee1503b2b7198f0d18d3c33bb88c/src/tools/dotnet/generation/dotnet-new/published-ct005/PublishedContractTests.cs#L83-L134)
從 revision 2 執行 `Change(4)`，錯用 `MarkChangesAsCommitted(99)` 時斷言
`InvalidOperationException`、version 仍是 2，並以 `Assert.Same` 確認唯一 pending event
仍是原物件；確認 revision 3 後，斷言 version=3、pending 為空。

[該固定 head 的 net8 hosted 結果](https://github.com/YuChia-Wei/ai-collaboration-framework/actions/runs/47069460507/job/144124833139)
記錄 5 executed，摘要為 `Failed: 0, Passed: 5, Skipped: 0, Total: 5`。
固定原碼有五個不同的 `[Fact]`，包含上述測試；hosted 摘要提供套件總數，沒有逐測試名稱列。
讀者可沿 CT-005 → 真實 test 名稱 → 操作／斷言 → 固定 head 結果追查，而不把數字
或測試名稱單獨當作語意覆蓋證明。這支持該測試邊界內 pending 批次的拒絕／確認行為；
沒有證明真實 event-store append、訂單 S1 或所有非同步流程。

目標實作後才填真實位置、呼叫／斷言、程式 revision、命令、環境、發現及執行的測試與
原始結果連結。失敗、skipped、blocked、not-run 與外部假設各自保留，不能用設計覆蓋率
或綠色測試名稱填補。規則更新後，舊結果仍綁舊版本；不改標為新規則已通過。

需要完整判準與證據規劃時用 `spec-compliance-validator plan-validation`；固定規格的語意
一致性審查用 `review-semantics`；真實目標結果與完整判準的符合性評估用 `assess-runtime`。
三者的規劃、語意、執行結論獨立。另選 CBF 時，結構有效性由實驗性技能
`problem-frame-author` 對固定 bytes/version 的真實 owner 結果提供；一般 presets
不安裝作者，也可使用真實 supplied owner result。兩者均缺席時結構層為
`unavailable`；一般例子不必轉成 CBF。已交付的 [Problem Frames 方法知識](knowledge-packages.md#明選-problem-frames-方法)
可獨立明選，與實驗性作者分開；#591 的原生測試設施／層級分工不在本教材擴充範圍。

## 六、誰讀寫同一條規則

下表對照現有來源能力，操作不因表格排列形成固定順序。寫入仍須目標明確授權，
各 skill 都不能自行接受業務政策；獨立 review 保持唯讀。

| Specialist／操作 | 讀取的共同來源 | 產出與可寫責任 | 遇到缺口或衝突 |
| --- | --- | --- | --- |
| [requirement-author explore/draft/normalize](../src/skills/requirement-author/SKILL.md) | 使用者需要、例子、既有規則／決策狀態 | 需求、規則與可觀察 AC；可保存探索問題 | 未知政策交給產品／需求 owner；不自選模型或機制 |
| [domain-model-designer explore/design/review](../src/skills/domain-model-designer/SKILL.md) | 已接受規則、語言、同一場景與模型 | 語言、狀態、不變量歸屬、業務一致性需求；review 不改受評物 | 未決業務政策保持未決；技術機制交架構 |
| [software-architect design/review](../src/skills/software-architect/SKILL.md) | 已接受模型、場景、契約與品質限制 | 組件、依賴、ports/adapters、失敗／恢復機制；review 唯讀 | 機制不能實現不變量時帶證據回 owner，不降低規則 |
| [spec-author draft/normalize](../src/skills/spec-author/SKILL.md) | 需求、已接受設計、來源 IDs／狀態 | 系統一般契約、拒絕效果、內嵌或引用的已確認情境；記錄允許編輯者 | 未知設計／規則不填成已接受；閉合 schema 外用允許的 companion |
| [test-designer design/review](../src/skills/test-designer/SKILL.md) | 已確認場景、規則、風險、設施 | 邊界、資料、獨立 oracle、觀察、覆蓋、選用正式 Test Spec；review 唯讀 | 預期衝突回原規則 owner；不改產品正確答案 |
| [slice-implementer](../src/skills/slice-implementer/SKILL.md)／[local-change-implementer](../src/skills/local-change-implementer/SKILL.md) | 已授權契約、完整設計與 IDs、目標規則 | 範圍內程式／測試、真實呼叫與斷言映射、實際檢查結果 | 新領域／架構決策回 owner；不默默刪斷言 |
| [spec-compliance-validator](../src/skills/spec-compliance-validator/SKILL.md) | 固定規格、全部判準、結構 owner 結果與真實證據 | 規劃、語意 findings 或範圍內證據結論 | 未具足 required evidence 為 unavailable，不替代執行 |
| [orchestrator orchestrate/resume](../src/skills/software-development-orchestrator/SKILL.md) | 已接受輸入、未決問題、實際狀態與原授權 | 選必要工作、交接與 checkpoint；不重寫專家規則 | 缺哪一個決定就回該 owner，不強迫每個技能都跑一次 |

**探索例子揭露未知規則：**「取消後又付款可否恢復保留？」不在 R1–R4。
作者保留問題及受影響場景，需求 owner 決定政策；需要時領域 owner 決定一致性歸屬，
架構 owner 評估機制，測試設計等待有權威的預期，不能因容易測而選答案。

**沿用已確認情境：** S1 已有前後值與拒絕結果，test-designer 直接補 D1/D2 的邊界與
oracle，實作者直接消費完整設計；不需重新請需求、模型或 spec 作者抄一次 S1。

## 七、用真實舊 Test Spec 示範最小遷移

舊樣本固定在提交 `6be7e6164a9156a01a2a28419d12c5228c593841`：
[ShipOrder Test Spec](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/6be7e6164a9156a01a2a28419d12c5228c593841/.dev/specs/tests/order/use-cases/ship-order.test-spec.md)
及其 [production spec](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/6be7e6164a9156a01a2a28419d12c5228c593841/.dev/specs/domains/order/usecase/ship-order.json)。
這是既有非空白規格，不是新範本；它是 whole-order `Shipped` 模型，輸入只有 `orderId`。
該版本沒有本教材的部分數量、取消與釋放規則，不能把 S1 硬寫回舊契約。

最小做法是保留舊檔位置、標題、Scenario 1／Scenario 2 的名稱與 GWT，以及原 production
相對連結；只在允許的 prose 中加入來源、引用與設計／結果界線。以下是可供目標審查的
**遷移片段**，沒有實際搬動歷史檔案，也不聲稱舊案例曾執行：

```markdown
## Related Production Spec

- `.dev/specs/domains/order/usecase/ship-order.json`
- Legacy source revision: 6be7e6164a9156a01a2a28419d12c5228c593841
- Whole-order behavior; partial shipment/cancellation is outside this contract.

## Given-When-Then

### Scenario 1: ship succeeds for an existing order

- Given: an existing order is loaded by id
- When: `ShipOrderCommand` is handled
- Then: observe the order status and compare it with production spec `constructorPostconditions[0]` at the bound revision
- And: persistence is performed
- And: an `OrderShipped` integration event is published

### Scenario 2: order does not exist

- Given: no order exists for the requested id
- When: `ShipOrderCommand` is handled
- Then: the operation fails with `KeyNotFoundException` or equivalent not-found semantics
- And: no status change is persisted
- And: no `OrderShipped` integration event is published

## Design sources and observations

| Existing identity | Expected source | Retained observations / design obligations |
| --- | --- | --- |
| Scenario 1 | production behavior, domainModelNotes, constructorPostconditions | repository load by id and save; Shipped status; integration publication; production specifies publication after persistence |
| Scenario 2 | production domainModelNotes plus this existing failure scenario | missing repository result; not-found semantics; no persisted status change; no integration publication |

- Primary: application; Secondary: contract (existing levels retained).
- Notes / Deferred Cases: Delivery ordering and duplicate publication concerns belong to Stage 5 runtime documentation and later integration specs.
- Execution: no command/environment/results supplied by this specimen; not established.
- Retain the existing scenario headings, Scenario List, Assertions and production path.
- Data/environment/risk gaps remain explicit; no inferred test IDs or passing runs.
```

此片段實際替換一處重複規則：舊 Scenario 1 的 `the order status becomes Shipped`，
改成引用固定 production `constructorPostconditions[0]`，該版本的預期仍是 `Shipped`。
測試的「觀察狀態並比對」義務留在 Scenario 1，不需要在測試規格另維護第二條狀態規則。
這是同義的引用遷移，沒有改成部分出貨；其餘 Then/And 暫留原義，以免不等價替換。

舊檔的 Scenario List、Assertions（repository load/save、status、publication、not-found）
與 Test Level 均有獨立設計價值，遷移時不能刪掉只剩 production 連結。
成功狀態、發布等重複規則可綁 production 來源；Scenario 2 的「不持久化／不發布」
在舊 test spec 有明文，production 未完整列出，不可假稱兩者已有完全等價條款再刪除。
若要升成一般失敗契約，先由其 owner 核對與接受，保留舊 Scenario 2 引用與差異。

舊 production 的「after persistence」與延後的 delivery ordering 是不同主張，不能因
保留後者就去掉前者，也不能反向聲稱 broker 送達順序已驗證。樣本沒有具體 fixtures、
環境命令或執行報告；這些是缺口。若目標原文另外已有資料、環境、風險、失敗紀錄及
有效連結，全部保留原版本和 ID，不以新範本覆蓋。

## 八、規則變更、粒度與版本選擇

例如改 R3 的釋放政策，先定位 S1.2，再沿 R1 的等式檢查 S1.3–S1.4、D2 的中間斷言，
以及 D1/D3 的終點 fixtures 是否仍代表可達狀態。規則 owner 先接受語意變更，
情境維護者重算期待，設計者重查 oracle 與邊界，實作者更新映射，執行者保留新舊結果；
不能只改表格數字而留下舊來源／通過標記。用穩定 IDs 和引用即可導航，不強制新工具。

| 選擇 | 適用情形 | 維護成本與本例建議 |
| --- | --- | --- |
| 規格內嵌情境 | 短歷程、同一 owner、讀者容易找到 | 同處修改較省同步；本次預設允許，沿用目標名稱與粒度 |
| 獨立閱讀入口／情境檔 | 多功能契約分散、共同閱讀常需跨文件 | 需明確維護者、來源版本與雙向引用；可像本手冊聚合，不複製出第二套規則 |
| 保留正式 Test Spec | 已有重要測試資料、環境、風險與斷言設計 | 保留有效內容與 IDs，逐項替換等價重複規則；不要求全量搬遷 |

## 九、適用版本與套件選用

歷程指引最早見於 `spec-author@0.3.4`、終點／序列與證據映射見於
`test-designer@0.4.17`。目前來源的 `spec-author@0.3.12` 可直接編寫行為情境，
並交付獨立大綱。操作 IDs 與目標 schema 維持原樣；`test-designer@0.4.23` 提供
optional allowlist，供 design/review 選讀正式 Test Spec、Gherkin 儲存及共通 BDD 邊界指引。
[spec-author metadata](../src/skills/spec-author/skill-package.yaml) 可選 engineering-common@0.4.5
與獨立的 problem-frames@0.1.0 方法包；
[test-designer metadata](../src/skills/test-designer/skill-package.yaml) 選用 engineering-common@0.4.5、
dotnet@0.3.11。實際讀取仍受套件、operation、binding 與 profile 限定，連結不是讀取授權，
allowlist 也不是必讀清單或規則採用。

現有 GWT／一般交接與 validator 已能承接這類場景，不必增加技能、固定檔名、Gherkin 或
管線。目標可在其既有契約下手動採用例子的表達方式，或選用實際 catalog 提供的相容套件；
使用前核對已發布 catalog、安裝 lock 與 runtime entry，本文列出來源能力不代表已發布或已安裝。
套件維護者更新實際修改的 package 及直接 consumers；目標維護者另外決定安裝／升版，
既有安裝不會隨來源文件更新。

執行所需指引與模板都在 `src` 套件內；這份手冊是閱讀教材，不是安裝後必需的資源。
