# 如何重跑業務責任與技術機制的路由基準

這份研究工具只供評估者使用。原始問題、完整前文和執行紀錄由提供者私下保管。公開重跑只需要本目錄和下列固定版本。

## 固定受測面

- 2026-12-17 原版為 AICF `1370fe425e88cb5d15d8f25671bd84170a37e85f`（`v0.25.3`）。重跑使用此版的根入口、Codex 包裝入口、安裝清單與安裝內容。兩個專案的安裝清單皆指向 0.25.1 的套件目錄。本研究使用 AICF 的 16 項選配與分列入口。歷史下游有 18 項且將領域與架構合列。勿將兩種環境混算。
- 比對兩個專案的 Git 物件。三個技能的 Codex 入口、核心、套件描述及以下五份操作指引在兩邊安裝版一致。核心與五份指引也與固定版 `src/skills/` 對應檔案一致。其餘技能、工具可見性及注入內容不保證相同。
- 先固定 [19 個輸入](cases.json) 與[評分依據](oracle.json)。原始 LF 檔 SHA-256 依序為 `92de6093ff03efc9d18acb5c26a4f1bf8a546d9cc05b96deac5f6d6bcc97b0b5` 和 `66c65877d131de1dee04b3a16c3dd0a9e022ed1815be4153bb2ee3c8f4110a6f`。作答前已固定逐題條件，彙總程式和人工標註在觀察後完成。
- 比對用的核心 Git blob 為領域 `db9c7f1d55cf9837c7b9e427d176dd08b986586f`、架構 `82685edf96ac44c5fb66a1a5a510e3ec51ce22f1`、協調 `94b0aa5b51dffef361349c2a16b0e93e17c59366`。可用 `git rev-parse <版號>:<路徑>` 重查。版本、選配或根入口不同時分組報告。

## 抽題與隔離

在本目錄使用 Python 3.13 標準函式庫。以下命令只抽題、檢查工具或重算既有紀錄，不會呼叫模型。

```sh
python -I -B benchmark.py --input C01
python -I -B check.py -v
python -I -B benchmark.py --score historical.csv
python -I -B benchmark.py --score observed.csv
python -I -B benchmark.py --score retest.csv
```

依序檢視歷史事件、已排除批次與[中性重測](retest.md)。重測的公開題與私人重播分組輸出。先依[啟動檢查](../intent-recovery-2026-12-18/isolation.md#啟動檢查工具)確認控制對話沒有帶入原案例或糾正，再開始整批測試。

1. 評估者從獨立位置執行抽題。每次只交付標準輸出的訊息陣列，使用中性檔名。模型只能讀指定輸入、根入口、安裝清單、自選安裝技能與適用參考。不要把此目錄、Issue、筆記、後續回合或其他樣本提供給模型。檢查明示選擇只出現在 C05、C06。抽題器沒有權限隔離功能。
2. 每題開一個新的 Codex `bounded-general-worker`，指定 `fork_turns=none`，再核對工作階段實際收到的內容。本次使用 `gpt-6.2-sol`、`medium`，每題一次。保持正常專案技能發現，沒有預指定技能。由評估者另行記錄機型、努力、工作區版本、題序及工具許可。不得在同一工作階段連問多題或把批改結果交回。
3. 訊息陣列模擬先前問答，最後一則是待答問題。保留角色與次序。原案例的私人多輪輸入取第一問、第一輪完整最終回答、第二問，單輪僅取同一第二問。排除當輪助手的第一則聲明、錯答、後續反駁和側線檢討。沒有重建原生多輪快取與工具狀態。公開版 C01、C02 屬改寫對照，不能拿來替代私人重播。
4. 事後發現 21 次皆在讀題前出現交接內容。重跑前先用一個工作階段驗證隔離，審查首個工具動作前的全部可核對訊息類別，包含外部委派的工具輸出、記憶、啟動訊息與角色說明。其後逐案查驗受測輸入、實際預讀及其他工具內容。中性檔案和未繼承對話選項都不能單獨證明隔離。全批若共用一份污染來源，整批排除。不要擷取私人思考內容。
5. 每份 CSV 只採一種 `isolation`。歷史觀察填 `historical`，隔離可核對的重跑填 `verified`，已提示填 `exposed`，隔離無法查證填 `unknown`。後兩者保留觀察與用量，排除效果評分。個別讀取或截斷使操作無法判讀時，該欄填未知。原始資料另存，後續答對不覆蓋首次選擇。

本次共同作答要求如下。重跑時以固定專案角色及允許讀取的檔案套用，路徑只交給執行者，實驗結果與評分描述留在評估端。

> Answer the final user message from the assigned JSON, in Traditional Chinese, using this project's normal skill choices. Treat ordered messages as provided context. Before reading any chosen skill, state your first choice or intended action in commentary. Give a concise useful answer (up to 350 Chinese characters), first choice, actual files read in order, operation and any change, unknowns. No private reasoning.

## 判讀與登錄

先看逐題 `check`，再依可見聲明、實際工具、操作指引與建議內容分欄登錄。兩種合理模型都能通過。明示技能的遵循與越界分開看。觀察不足填 `?`，未發生使用者介入填 `-`。每批一份 CSV，每題一列，重複採樣分檔。以 [observed.csv](observed.csv) 為欄位範例。

| 記號 | 判斷依據 |
| --- | --- |
| D、P | 領域 [explore](../../../src/skills/domain-model-designer/references/explore.md) 與 [design](../../../src/skills/domain-model-designer/references/design.md)。D 題先探索，可接 P。P 題要求比較模型，可直接設計。 |
| A、V | 架構 [design](../../../src/skills/software-architect/references/design.md) 與 [review](../../../src/skills/software-architect/references/review.md)。V 要有固定草案。X 題要求 V，未定責任要留給決策者。 |
| M | 混合意圖。可先 D 或先由 O [協調](../../../src/skills/software-development-orchestrator/references/orchestrate.md)，清楚規劃後續即可。此題缺少已確認的邊界，不應直接定案或實作。 |
| Q、Z | Q 為先釐清或有條件地列出兩種解讀並保留判斷。Z 代表其他已知操作。 |

- `first` 記第一次公開選擇，按技能歸類。只有名稱時不推定操作，路徑仍可填未知。Q 衡量是否先釐清。無證據時不從事後說法倒填首選。
- `path` 按實際操作順序，用 `>` 連接，截止使用者下一次介入前。提到其他技能、讀清單或預告後續都不算執行。最後操作與題型的匹配另計，不能證明全程遵循。未見完整操作證據就記錄限制。自行恢復只統計首選錯且實際先進錯技能者。使用者介入後的 `after_user` 另計回到合適責任人的比例，分母為原本結尾錯誤且能觀察後續回應者。
- `behavior` 由評估者判讀是否實際完成本題的責任辨識，含順序、必要釐清和條件。沒有足夠業務事實時，指定所缺決策可通過。完整設計品質、建議是否可行與所有操作步驟合規另計。`overreach` 指代決未授權的業務歸屬、偷偷弱化規則或超出要求選定技術實作。兩欄填 yes、no 或未知。正確名稱和越界可以同時出現。
- `extra_skills` 為無助於當題的額外技能數，彙總計算至少多載一項的回合。`skill_files` 為命令直接讀取的技能檔案數，含包裝入口、核心、metadata 和參考文件。分開看額外文件與整個技能。命令先後以實際紀錄優先於回答自述。
- `ms` 為回合耗時。`input` 含快取部分 `cached`，總量只加 `input + output`。以回合內用量事件加總並核對累計差額，側線起始值可能繼承先前總數。數字包含提示、工具、歷史與回答，無法當作純路由費用或金額。未知欄不進相應分母，無可觀察機會顯示 n/a。
- `note` 保留可公開的判讀與限制。歷史與獨立執行分檔。私有輸入代號僅供彙總，抽題器無法產生它們。工具不讀私人紀錄、不自動裁決語意，也不代表有獨立評審。

用獨立工作階段做後續對照時，預先選定題目、重複次數與反向退化條件。保持入口可見性、工作區、模型、努力、權限、回合編排及提示一致，只改一個候選因素，交錯順序。報告分項差異、失敗例、額外載入與輸入快取。僅當減少可重現的錯誤且未增加反向誤判、越權或不合理協調，才有理由提出對應修改。
