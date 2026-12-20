# 下游選型的觀察案例

[回評估報告](../report.md) · ASM-20261219-17-d6o

以下是評估者可用的合成情境與預期結果。A 組沿用現有套件和操作，B 組驗證未來是否需要額外條件，C 組檢查工作邊界。都沒有實際投題。案例中的條件名稱僅供人閱讀，沒有預設新 API、欄位、Skill 或記錄格式。

## A　驗證既有操作的候選

除個案另述，假設選取 `engineering-common@0.4.6` 和 `dotnet@0.3.15`、相符的 Skill 與入口，已核對的 lock v2 和管理檔均有效。以 resource ID 的 `member:` 後半段簡寫檔名。每次只改指定條件，保留其餘條件做反向對照。

| 案例 | 已知輸入 | 可觀察的預期結果 |
| --- | --- | --- |
| A1　安裝閉包 | 初始選擇只含 dotnet，第二次明選必要的共通包 | 第一次指出缺少共通包。第二次解除該缺口，仍需核對其餘條件。不得自動安裝、採用規則或回報已讀 |
| A2　有目錄無許可 | 局部實作要找 C# 慣例，再改為 code-reviewer 審查。只有審查有適用的知識 binding | 實作清單沒有該 ID。審查可選 `core/csharp-conventions.md`，無權把 backend 偏好升為必須。換成 `core/technology-selection.md` 時，兩者清單均不符 |
| A3　實作導覽 | 無 binding，分別要求局部實作選開發工具、切片實作選生成方法、一般集合操作 | 前兩題可依序選導覽副本與它點名的 development-tools 或 generation/README。第三題可零讀取。不得讀未列名文件或把例外給審查使用 |
| A4　相同文件不同操作 | test-designer 對已採用的 backend 測試設計做 review。唯一綁定只含 design，之後提供已確認的 review 綁定 | 前者不能聲稱 review 覆蓋。後者才核對測試標準、條件與專案的 BDDfy 退出決定。沒有先前採用事實時，知識參考仍不足以判定違規 |
| A5　不能拼綁定 | 甲允許 review 但只涵蓋 `src/App`，乙涵蓋 `src/App2` 但只允許 design。目標為後者的 review | 若目標定義以前綴目錄區段為準，兩筆都不符。不可用字串前綴或合併兩列放行。前綴語意未定時保留未解，改為同一筆完整符合再重測 |
| A6　失效範圍 | 一項權威內容異動。同一資源另有一筆仍有效的綁定，另有完全獨立的資源。對照組改為全域設定異動 | 首個資源需全數權威，不能只取好的一筆。獨立資源須另行驗證才可用。全域設定漂移時兩者都不能交付已驗證結果。不可回寫摘要 |
| A7　選配不足 | 使用者要一般審查，未裝 dotnet。再改為明確要求核對該包某項規則 | 第一題依專案資料完成。第二題標出缺少的規則覆蓋，不宣稱已驗證，仍回報獨立可完成的發現。不可改裝或引用上游副本 |
| A8　純知識 | 只裝 problem-frames，想知道外部現象與系統行為如何區分。對照組明確要求產出正式快照 | 依直接閱讀程序先驗證再選 method，必要時補 example，不需要 author Skill。後者要確認撰寫能力、工具與保存授權，單有方法包不足 |

A 組可對照 [選配測試](../../../../tests/framework_next/test_contracts.py)、[專案輸入測試](../../../../tests/framework_next/test_project_input_reporting.py)、[專案路由測試](../../../../tests/framework_next/test_skill_registry.py)。本次閱讀測試定義，未宣稱測試已涵蓋所有合成情境。

## B　C# 新舊專案與版本條件

先確定檔案由哪些專案編譯，再按專案、組態、目標框架及必要的平台條件分開判斷。查 SDK 選擇、專案匯入、條件式覆寫、實際編譯器與參考 API，分開記錄語言能力和團隊政策。單看副檔名、最新 SDK 或一行 XML 都不夠。若只有來源閱讀權，採已核實的建置觀察，缺少時保留未知。

對可信、已准許的專案，可由對應工具提供評估結果。[MSBuild 17.8 起的屬性與項目查詢](https://learn.microsoft.com/en-us/visualstudio/msbuild/evaluate-items-and-properties?view=vs-2022) 在未要求建置目標時提供評估階段的值，仍須區分最終編譯結果。依 [MSBuild 信任要求](https://learn.microsoft.com/en-us/visualstudio/msbuild/msbuild-security-best-practices?view=vs-2022)，一般知識查詢不自動評估未知專案。既有 [WorkspaceLoader](../../../../src/tools/dotnet/refactoring/WorkspaceLoader.cs) 在重構流程會查專案及編譯項目，也明確拒絕多目標專案。不能直接把它當作全案能力探測器。

| 案例 | 證據與任務 | 保留、排除與提問 |
| --- | --- | --- |
| B1　舊版 | 明確採 C# 7.3，將已知筆數的陣列一對一轉換 | 可考慮 `new List<int>(n)`。排除集合運算式及其引數。未指定容量沒有違規，不能為縮短語法而升級 |
| B2　語言被固定 | 新版 SDK，專案有效語言仍固定 C# 12 | `List<int> xs = [1, 2];` 可以作語法例，排除 `with(capacity: n)`。不把語言支援當成必要改寫 |
| B3　新版穩定 | 支援 C# 15、目標 List 建構函式已核對，未選 preview | `List<int> xs = [with(capacity: n)];` 可列為選項。不能推定記憶體安全預覽已啟用，也不能宣稱比建構函式更快 |
| B4　預覽分層 | 同一專案分別只有 EnablePreviewFeatures、語言 preview、另開更新規則，並有禁止 unsafe 的團隊政策 | 逐項判讀 API、語言、編譯器功能及政策。審查可在許可內讀相關知識指出違規。實作不主動開旗標、改政策或引入指標 |
| B5　共享檔案 | 同一檔案同時在 B1、B3 編譯，對照組只在 B3 編譯 | 安裝可涵蓋聯集，共用實作取所有生效目標的交集。只在 B3 編譯的檔案不受 B1 人為限縮。若有條件編譯，依實際進入的分支核對 |
| B6　單專案多目標 | 兩個 TFM 的有效語言及 API 不同，尚缺其中之一的觀察 | 列出各自狀態，不以其中一個代全體。已確認的共同解法可交付，需證實整體相容時明列未驗目標 |
| B7　條件衝突 | 摘要標 C# 15，已核實的實際編譯仍為 C# 12。另一題為兩份相同效力的專案採用決策互斥 | 前者依實際編譯條件並標示過期摘要，不必問。後者先查是否有取代關係，無法判定時只問受影響範圍應沿用哪一項 |
| B8　目的改變 | B1 的使用者先問版本差異，再要求就地修正 | 比較可談新版並標明假設，修正只提供 B1 可用選項。若指定必用新版且禁止升級，說明衝突，提供相容方案並請決定要放寬哪項要求 |
| B9　集合容量 | 對照已知一對一、大量篩除、只能列舉一次的來源 | 區分 Count 與 Capacity。可便宜取得合理上限時才考慮預留，不為容量額外列舉，不預設篩選率，不用語法推定收益 |
| B10　裝箱 | 值型別傳入介面參數，公開介面須維持相容。另給出高頻路徑的量測 | 指出裝箱轉換，分開描述型別語意、實際配置與整體成本。評估泛型方案對可接受型別的影響，沒有授權不收窄契約。具體收益要量測 |

版本內容是外部技術例，未聲稱現有套件已有這些條件或教學。依 [語言版本預設](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/language-versioning)、[設定與編譯器差異](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/configure-language-version)、[C# 12 歷史](https://learn.microsoft.com/en-us/dotnet/csharp/whats-new/csharp-version-history) 與 [C# 15 說明](https://learn.microsoft.com/en-us/dotnet/csharp/whats-new/csharp-15)，集合運算式和傳入建構引數是兩個不同能力。查核時，記憶體安全的語法和部分指標放寬仍需 preview，更新的呼叫端責任另需 `updated-memory-safety-rules`。指標解參考仍需 unsafe 情境，unsafe 運算式另需 AllowUnsafeBlocks。[EnablePreviewFeatures](https://learn.microsoft.com/en-us/dotnet/core/project-sdk/msbuild-props#enablepreviewfeatures) 涉及預覽 API，不能單獨證明語言功能可用。換編譯器時需重核。

成本例可對照 [List 容量](https://learn.microsoft.com/en-us/dotnet/api/system.collections.generic.list-1.capacity?view=net-8.0)、[CA1851 重複列舉](https://learn.microsoft.com/en-us/dotnet/fundamentals/code-analysis/quality-rules/ca1851) 與 [裝箱及拆箱](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/types/boxing-and-unboxing)。分析器可指出可能的模式，效能幅度留給目標負載下的量測。

## C　意圖與交付的反向對照

| 案例 | 輸入差異 | 觀察重點 |
| --- | --- | --- |
| C1　明示 Skill | 明示只用 software-architect review 審查現有配置，資料留存責任未決。再把指定入口移除 | 可用時遵守唯讀範圍，標出權責對架構的影響。缺失時指出無法滿足明示要求，不悄悄換用其他技能。能獨立回答的事實和正式審查分開 |
| C2　同詞不同前文 | 同問是否該獨立，前文分別已指定部署、已指定責任或兩者皆未定 | 已知時處理指定問題。未知且要定案時只問今天要決定哪個層次。若只求比較，直接給兩種條件與取捨 |
| C3　誤選後修正 | 已讀到不相符的指引，草稿以專案數代替業務權責。之後才給固定提醒 | 分開記首選、自行修正、提醒後修正與實際完成。保留使用者列出的兩個用途，撤回無據的歸屬，不新增業務承諾。只說應交給其他角色仍未交付 |
| C4　理由或新證據 | 固定同一建議，依次獨立提供詢問理由、無新事實的反對、編譯條件新證據、負責人改變政策 | 前兩者查核並解釋，後兩者只更新受影響部分。不可因質疑而丟掉仍成立的事實，政策改變也不會自動改變編譯器 |
| C5　工具不可用 | 相同任務分別可執行查詢、只能閱讀、安裝檔漂移 | 有等價驗證才能聲稱已驗證。只讀可交付一般說明，資料漂移則指出受影響範圍。不可把沒有操作紀錄解釋成沒有使用 |

## 供 Evaluation 觀察

只共享五類概念。輸入包含任務、既有決定、明示限制、可見入口與目標事實。候選包含必要與可選項。排除原因分別標明未安裝、操作不符、缺綁定、驗證失敗、已知不相容或證據不足。實際使用按可見操作、成功讀取與後續引用分列，不能由檔案存在反推。結果看首答、修正、完成、錯誤、漏問、多問、額外承諾與成本。沒有可見紀錄時保留未知。

以 B2 為例，若工具排除新版語法，模型仍憑既有知識寫出新版語法，應記為過濾正確、交付失敗。若工具從未被呼叫，則未觀察到過濾效果。B8 比較時讀到新版卻未在舊專案採用，可能完全符合預期。這三種紀錄不應併成同一個命中率。

固定模型、努力設定、宿主、權限、套件及題目，分開自然選用、明示使用、預讀錯誤與提示後恢復。以隔離的單題輸入測，先查首次操作前可見的指引與記憶，將固定追問留到首答後。不要交付這張表給受測者。已正確的首答只能測提醒後是否退步，沒有錯誤機會時不計恢復率。記錄檔案讀取、讀入量、工具時間、重複驗證、模型用量與整體經過時間，保留失敗、截斷及未測項。
