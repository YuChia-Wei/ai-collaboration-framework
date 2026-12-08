# 路徑預算與拒絕處理

[安裝手冊](installation.md#2-目錄與工作目錄規則) · [精確復原](recovery.md)

這份說明適用目前 Catalog 1／Engine 2 的選取與安裝流程。完整路徑上限為
240 個 UTF-16 code units，單一 segment 上限為 255；非 BMP 字元佔兩個單元。
這是引擎的保守拒絕政策，不是 Windows、Git 或所有檔案系統的通用能力上限。
已發布封存檔使用其內附引擎；來源文件更新不會改變舊版的診斷或支援範圍。

## 各階段的責任

| 階段 | 責任與預檢 | 證據邊界 |
| --- | --- | --- |
| Git checkout | Git／執行客戶端建立工作目錄；來源建置要求精確 commit 與來源一致性 | 安裝引擎尚未執行，不會預防 Git 或客戶端註冊失敗；不能將 access denied 推論為路徑超限 |
| 封存解壓 | 解壓工具與操作者選目的地並核對封存／內容 hashes | 引擎不攔截外部解壓；在很深的目錄解壓可能先失敗，應先選短的明確位置 |
| Catalog 建置 | 來源工具 `tools/build-catalog.py` 使用產品 emitter，於配置輸出與 scratch 目錄前檢查選取 payload、metadata 及實際 run 前綴 | 來源工具不屬於下游 engine；來源 checkout 與外部封存寫入另有責任 |
| Engine bundle | 來源工具選定 `engine-output-root`，檢查 `engine-<32 hex>/` 下的 engine 成員與 `engine.json` | 角色為 `output`、階段為 `engine-package`；不是目標專案安裝 |
| Subset | 公開 `engine/src/tools/derive-subset.py` 於配置目錄前檢查選取 payload、metadata、output 及 scratch | 根目錄須直接、明確、既存且符合互斥條件；不能用未選取內容估算通用上限 |
| Plan | 公開 maintenance API 的 `plan` 計算 project、candidate、engine、scratch、staging、recovery；涵蓋控制檔、project edits、同層短名與 recovery objects | 唯讀預覽，不配置 operation、不取得 writer exclusion，也不是原生寫入驗收 |
| Apply | 以真實 operation ID 重查實際布局、碰撞及 volume；預算檢查在首次 guard 寫入前 | 只有成功回應及後續 readback 支持該次配置完成；短根成功不證明近上限成功 |
| Recover | 以原 operation、engine pin、project／recovery 根目錄重查精確布局，再執行 finish／restore | 不得搬移或改名來繞過拒絕；完成的 operation 只能作匹配狀態的唯讀重播 |
| Cleanup | 復原只處理該 operation 的已驗證同層暫存；一般 apply 的移除受舊 ownership 限制，breaking reinstall 另有 Git baseline 與精確清理契約 | 沒有通用遞迴 cleanup 命令；保留的 scratch／staging／recovery 不是可任意刪除的垃圾 |

來源庫另外保留 `tools/build-development.py`、`tools/build-candidate.py` 與
`assembly.assemble*` 的 schema-1／schema-2 相容入口。它們不等於目前
Catalog／Engine 2 發布與安裝路線，本次近邊界驗收不將它們納入新的支援承諾。
維護舊格式須先選定其相容版本、既有支援義務及可用程序；檔案仍存在或使用
同一個 `OwnedDirectory`，都不能證明它具有目前 emitter 的整體預檢或驗收。

## 依選取布局計算

對每個根角色分別列出實際會讀寫的相對路徑。若根目錄沒有結尾分隔符，
令 `R` 是根目錄的 UTF-16 單元數、`L` 是含生成前綴的相對路徑單元數，
非空 member 的完整長度為 `R + 1 + L`；根本身則為 `R`。每個 segment
也要計量。`R <= 240 - 1 - max(L)` 只是在這份選取布局的必要條件，
仍須通過根目錄、相對名稱、containment、碰撞、檔案系統及復原契約。

計算時至少包含：

- Catalog／subset output：`catalog-<32 hex>/...` 或 `subset-<32 hex>/...`；scratch 則是 `scratch-<32 hex>/...`。payload 與 metadata 都算。
- Project：新舊 managed members、明列 project edits、protected inputs、lock／markers／guard，以及每個受影響父目錄下的 `.fi-<12 hex>`。
- Candidate／engine：實際選取的 payload、metadata 與 pin 所列 engine 成員。
- Scratch：`i-<32 hex>/` 下的候選 metadata、`plan.json` 與 lock。
- Staging：`i-<32 hex>/` 下的 add／change destination 與 lock。
- Recovery：`i-<32 hex>/operation.json` 與 `i-<32 hex>/objects/<64 hex>`；最後一個相對布局為 107 個 ASCII 單元。

`plan` 回應中的 `plan.path_budget` 回報選定布局的 `checked_paths`、
`maximum_full_path_utf16`、`maximum_segment_utf16` 與上限。它不提供通用
53／80 字元根上限；[安裝手冊](installation.md#2-目錄與工作目錄規則)中的
v0.19.0 例子是歷史選取計量，不能套用到新版或另一份 selection。

## 短根目錄的起始建議

初次配置可先把工具相關的 archive 解壓、catalog／subset output、engine、
candidate、scratch、staging、recovery 根控制在 **40 個 UTF-16 單元以內**，
project 根先以 **100 單元以內**估算；包含 drive／分隔符，非 BMP 字元計兩單元。
這是保留餘裕的起點，並非保證成功或新增固定上限。實際選取只要有一個布局超限，
就必須把對應根縮短；既有 operation 則保留原路徑按 recovery 契約處理。

例如 40 單元的 subset output 根只剩 `240 - 40 - 1 = 199` 單元給相對布局。
`subset-<32 hex>/payload/` 本身佔 48 單元，因此選取的 destination 最多剩
151 單元；不是所有套件選擇都符合。staging 的 `i-<32 hex>/` 佔 35 單元，
同樣 40 單元根只剩 164 單元給 destination。100 單元 project 根則只有
139 單元給 destination／control／同層暫存的最長布局。recovery 的 107
單元相對布局在 40 單元根合計 148，仍須計算該次其他路徑。

例如 v0.24.0 明選 `problem-frame-author` 與 Codex 的實際 subset，最長
candidate 相對 member 為 78 單元
（`payload/.ai/core/skills/problem-frame-author/schemas/cbf-record-v1.schema.json`），
最長 project destination 為 70 單元。40 單元 subset output 根加上 40 單元
生成目錄前綴及該 member，合計 `40 + 1 + 40 + 78 = 159`；100 單元
project 根加該 destination 為 171。這只是該選擇的 member 計量，仍要計入
project edits、舊 inventory、控制檔、同層暫存與其他根，不能推論完整 catalog
也適用相同長度。

取得實際候選後，量測 `metadata/files.json` 的 `files[].destination` 與
`files[].path`，再加入本頁列出的 operation 前綴、project edits 和控制檔；
用 `R <= 240 - 1 - max(L)` 分別回算各根。derive 的 output 根還要計入
生成的 subset 目錄，不能直接把 candidate 根的長度當成 output 根長度。
最後以新 plan 的 `path_budget` 和實際 apply 預檢為準；本頁歷史 239／240
試驗的布局值只用來說明計算，不代表 v0.24.0 所有選取已重跑驗收。

## 讀取診斷與下一步

`path-budget` 保留 `unsupported` 拒絕語意。maintenance API 維持原有
`diagnostics[].code/path/reason/next_action`；`reason` 指出穩定階段、根角色、
根長度、完整路徑／最大 segment 的實測單元數與上限，`path` 僅為有界相對路徑。
不輸出主機根目錄或底層例外字串。Catalog／subset CLI 的錯誤 JSON 維持
`outcome/code/reason` 三個欄位，將同一診斷、相對 member 與下一步放入 `reason`；
消費者應依 `code` 分類，不依自然語言文字解析固定 schema。

生成或 plan 超限時，縮短診斷指定的根角色並重新計算全部布局；apply 前須重新
產生並審閱 plan。若已存在 operation，先保留它並走原始路徑上的精確復原。
不修改主機全域 long-path 設定來跳過預檢。

若相對布局即使放在最短根也無法容納，須改選支援的 package／layout，或由來源
擁有者修正再重新產生；不能手動改 managed 檔名。`path-limit` 表示更早的相對
路徑長度／深度限制，縮短根無法解決。權限、非直接根、來源 bootstrap、名稱或
客戶端註冊拒絕保留各自分類，不自動改標成 `path-budget`。

原生驗收需另保留候選身分、選取、根角色計量、公開入口回應與 readback，並確認
超限在受影響寫入前停止。segment／相對路徑案例若已被更早限制拒絕，就記錄
該拒絕；不為了湊滿 255 邊界而宣稱存在不可達的成功組合。

## 2026-10-30 的原生驗收範圍

固定來源 `0d79867ca0cf9cbedd11ae6499c2bd74ddbebbc6` 的本機候選，使用
Windows 本機 NTFS、`local-change-implementer` 與 Codex adapter 選取，
經封裝內公開 CLI 驗證。候選 ZIP SHA-256 為
`b9287e2650015c6f67bd64adddc5210153300238185c709ce1a0d3050d93a684`。
這是未發布的固定候選驗收，不是任何已發布資產或全平台認證。

| 情境 | 實際結果 |
| --- | --- |
| ASCII 完整路徑 239 UTF-16 單元 | subset 產生、plan、apply、inspect 成功；4 個 managed 檔案逐一 hash 核對，3 個原有檔案保留 |
| 含非 BMP 字元根目錄，完整路徑 240 單元 | 同一組公開操作成功；plan 計量 74 個路徑，最大 segment 70 單元 |
| subset output／scratch 為 241 單元 | `path-budget` 拒絕，未配置輸出或 scratch 子目錄 |
| project／scratch／staging／recovery 選定路徑為 241 單元 | plan 與 apply 都拒絕；相關根目錄的檔案內容快照不變 |
| 239 配置的 finish、240 配置的 restore | 原生 read handle 不允許 delete sharing，造成替換失敗並回報 `recovery-needed`；關閉 handle 後，以精確 operation 完成復原 |
| 復原身分與 cleanup | 錯誤 operation digest 無寫入拒絕；原 operation 保留、已驗證同層暫存及 markers 移除、無關 `.fi-` 檔保留；restore 的完整檔案快照回到原狀，重播為 `already-matching` |

上述首次安裝的 project／scratch／staging／recovery／engine 根長度，
在 239 情境分別為 170／176／139／131／192 單元，240 情境各增加一單元。
對應最長相對布局為 68／62／99／107／46 單元。這些數字只屬於該選取；
已安裝且無差異的操作不配置相同 staging payload，不能套用首次安裝的布局。
project edit 另以 README 內容修改驗證復原，純回歸案例涵蓋較長同層名稱及
staging content reference 的 plan 計量。

測試沒有修改 Git／Windows 全域 long-path 設定，也沒有模擬或繞過引擎的
檔案系統後端。受控替換失敗不等於程序終止或斷電測試；不宣稱所有選取、
檔案系統、歷史 assembly 格式、外部解壓或客戶端 worktree 註冊均已驗收。
