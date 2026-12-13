# Sub-agent 模型政策、客製資源與升級分流

角色描述工作邊界；模型政策決定每次任務的模型與推理深度。兩者分開維護，
讓模型改版、成本偏好與下游客製不必跟著 framework 發布，也不必修改 managed core。

## 所有權與交付

| 內容 | Owner／更新方式 |
| --- | --- |
| `.ai/core/sub-agents` 與由 lock 管理的 runtime entries | framework 套件，使用原安裝 plan/apply |
| `.ai/project/sub-agent-policy.json` | 專案自有，管理工具只在明確 apply 時更新 |
| `.ai/project/sub-agent-registry.json` | 專案自有的來源、資源閉包、整合證據引用與用途路由 |
| `.ai/project/sub-agents/<project-id>/` | 自建／明確衍生的原稿與必要參考資源，不放進 managed core |
| registry 明確登記的 runtime entries | 專案投影；與原稿相同 bytes，由資源管理 plan/apply 更新 |
| `.codex/config.toml`、`.claude/settings.json` | 專案／runtime 自有，明確檢視與合併必要設定 |
| 未登記、自建或既有本地 agent entries | 保留原 owner，不自動接管、覆蓋或刪除 |

管理工具是 pinned engine 的 `src/tools/manage-sub-agents.py`，不是新 installer
或必裝 skill。只安裝角色不代表外部 engine 已存在。使用與該 engine 完全一致的
pin；更新 framework 不更新 policy、不把它加入 lock，也不擅自採納新版預設。
舊 engine closure 僅可作歷史 catalog/lock 的讀取資料；實際執行仍須驗證現行完整 pin。
Policy 與 registry 各自版本化。初始 policy 提案採 version 2，既有 version 1 仍可讀寫。
Registry 維持 version 1，不加入 framework lock。模型政策與角色內容可各自更新。

## 初始政策與任務選擇

`defaults` 只提出初始政策，不在檔案缺失時偷偷啟用。

| 任務 | Codex | Claude Code |
| --- | --- | --- |
| 步驟清楚且範圍有限的清點、翻譯、彙整（`inventory`、`translation`、`synthesis`） | `gpt-6-luna` / medium | Haiku / 省略 effort |
| 日常推理、實作和審查（`general-reasoning`、`implementation`、`semantic-review`、`independent-review`） | `gpt-6.2-sol` / medium | Sonnet / medium |
| 圖像、畫面或版面辨識（`visual-recognition`） | `gpt-6.1-terra` / medium | Sonnet / medium |
| 明確選取 premium 且另行授權 | `gpt-6.3-astra` / medium | Opus / medium |

優先用確定性工具完成可機械化工作。依實際任務分類。當清點、翻譯或彙整需要綜合判斷，
可選一般推理任務。角色的 `default_task` 提供起始建議。任務對應、模型 ID 與 effort
皆可由專案修改。
提高 effort 或採用新模型仍受已接受範圍約束；不能藉改 policy 隱藏新的成本決定。
已知 Astra/Opus 不得配置在普通 tier；未來未知模型的能力／成本分類由 owner 決定。
premium 的 `authority_ref` 只是傳入的授權依據，工具不驗證人的同意、不執行模型。

## Provider 差異

Codex 解析順序為 custom profile > explicit spawn > `[agents]` default > parent。
因此 task 型 Codex profiles 由每次委派傳入明確的 model 和 effort。
下列 Luna 設定是可另行合併的低成本 native 預設，日常委派仍須明確選型。

```toml
[agents]
default_subagent_model = "gpt-6-luna"
default_subagent_reasoning_effort = "medium"
```

若完整歷史 fork 不接受模型覆寫，使用 fresh bounded context，交代必要來源、
授權與輸出；不能藉由省略 override 回到 Astra。

Claude 的模型與 effort 依專案政策選擇，再用已驗證 engine 的
[task resolver（`resolve`／`route-resolve`）](#管理介面) 檢查相容性；下節提供實際指令。
版本與能力條件以該 resolver 及呼叫者提供的 `observations` 為準。
政策若為 `effort: null`，呼叫時省略 effort 覆寫，並核對 runtime 的有效設定。

環境預設可選擇性合併，例如：

```json
{"env":{"CLAUDE_CODE_SUBAGENT_MODEL":"haiku"}}
```

這是預設值，不能取代任務選型。核對角色 frontmatter、managed／local／user／shell
與 provider 設定，尤其 `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`、
`CLAUDE_CODE_EFFORT_LEVEL`。能力不足或強制覆寫與選型衝突時停止處理，不默默換型。
沒有 observations 時，可用性維持 unknown；caller-observed 仍須與實際呼叫分開記錄。
內建 Explore／Plan 與自有角色各自核對有效設定；alias 可依 provider 改用確切 ID。

Provider 設定參考：[Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)、
[Claude subagents](https://code.claude.com/docs/en/sub-agents)、
[Claude models](https://code.claude.com/docs/en/model-config)、
[Claude settings](https://code.claude.com/docs/en/settings)。原參考查核日期：2026-10-22；
本次未重新查核外部頁面。

## 管理介面

使用隔離 Python，從 stdin 傳入 JSON。每個 request 都需要 `engine_root` 與
獨立取得的完整 `engine` pin，不載入 ambient/source checkout 來補缺檔：

```text
python -I -B <engine-root>/src/tools/manage-sub-agents.py < request.json
```

以下只列 operation 欄位；實際 request 加上上述 engine 欄位。

| operation | 其他輸入 | 結果 |
| --- | --- | --- |
| defaults | 無 | version 2 初始政策與 native settings 建議；無寫入 |
| inspect | project_root | policy、raw SHA、ownership，或 missing |
| migration-plan | project_root，可選 baseline_id | 比對歷史預設與現況，提供保留客製的政策提案，見[升級既有模型政策](#升級既有模型政策) |
| plan | project_root、proposed | 綁定前後 bytes 的 plan、plan_sha256；唯讀 |
| apply | project_root、plan、plan_sha256 | 只原子更新固定 policy 路徑；拒絕 stale plan |
| resolve | project_root、adapter、task；可選 tier、authority_ref、observations、profile | task-specific dispatch 建議；缺政策時拒絕，不繼承 |
| compare | baseline、local、candidate（各為 policy document；baseline 可 null） | 三方欄位差異；缺 base 明示，不自動合併／採納 |
| registry-inspect | project_root | 登記來源、local delta、資源／投影漂移、managed drift、未知 entry |
| registry-plan | project_root、proposed registry、files；可選 adopt、detach | 明確原稿與投影變更、全部 preimages、lock pin；唯讀 |
| registry-apply | project_root、plan、plan_sha256 | 寫入選定專案原稿／投影，最後發布 registry；可續作 |
| role-compare | project_root、candidates | 完整 declared members 的三方差異、能力候選與 runtime 碰撞 |
| route-resolve | project_root、purpose、adapter、task；可選 tier、authority_ref、observations | 檢查明確路由的資源閉包，再解析模型選擇 |
| layout-inspect | project_root | 實際專案目錄、完整檔案清單與 lock identity；唯讀 |
| layout-plan | project_root | 從舊目錄遷移的完整前後內容、參照修改與 lock transition；唯讀 |
| layout-apply | project_root、plan、plan_sha256 | 套用已接受的遷移；可續作，拒絕漂移與重播覆寫 |

Policy schema versions 1 和 2 都包含 `on_unavailable: stop`、`tasks`、
`adapters` 與 `extensions`。兩個版本都支援共用的 `routine`、`reasoning`
與 `premium` tiers。Version 2 可為 Codex 加上 `visual` tier，也可為同一任務
指定兩個 adapter 的 tier，例如
`"visual-recognition": {"codex": "visual", "claude": "reasoning"}`。
正式 reader/writer 為 engine 中的 `distribution.subagent_policy`，會拒絕未知版本與欄位，
保留合法 extensions。

`defaults`、`inspect`、`plan`、`migration-plan` 和 framework 升級皆保留現有 policy。
單檔 atomic replacement 搭配
exclusive writer guard，配合 raw SHA 檢查；外部編輯器不遵守 guard 的競爭仍須避免。
遇到遺留 `.json.writer`，確認原 writer 已停止後再由 owner 處理，不自動刪除。

`observations` 是 caller 明確提供的 adapter、runtime_version、models
（每筆 model 與 efforts）、forced_model、forced_effort。無 observations 時只回報
configured/availability unknown；有匹配資料時為 selected/caller-observed，兩者
都不是 invocation observed。`profile` 可提供 model/effort，用於拒絕 Codex 固定
profile 與 task 的衝突。caller 須提供實際有效設定，工具不讀私人 credentials。

## 升級與客製協調

### 升級既有模型政策

本節的 `migration-plan` 與安裝提示是 [0.25.1 的預備變更](upgrade-0-25-1.md)，
0.25.0 的引擎尚未提供。使用舊引擎時先用 `inspect` 和 `defaults` 比對內容。
新引擎在已安裝且無受管漂移的檢查、既有安裝的成功預覽及成功套用時回傳
[`details.sub_agent_policy`](installation.md#升版後的協作入口對齊)。
先看 `status`，再用同一套已驗證的 engine 執行上方管理介面。

| 狀態 | 下一步 |
| --- | --- |
| `missing` | 尚未初始化。需要使用時檢視 `defaults`，選定 `proposed` 後另做 `plan` 與 `apply`。 |
| `unavailable` | 用管理工具的 `inspect` 查路徑、讀取權限與內容格式。保留原檔，先解決問題。 |
| `different` | 檢視 `matching_preset` 和 `missing_tasks`。有些差異是刻意的專案決定。 |
| `aligned` | 政策內容與本次 engine 預設相同，仍須另查可用性、授權及實際呼叫。 |

例如，既有專案保留第 1 版政策。先用下列 operation 欄位預覽，並補上
[`engine_root` 與 `engine`](#管理介面)。路徑請換成實際的專案絕對路徑。

```json
{"operation":"migration-plan","project_root":"C:\\work\\example"}
```

1. 完整內容符合歷史預設時，可直接比對。`initial-v1` 會提出升到第 2 版、
   加入一般推理與視覺任務、更新 Sol 和 premium 選型。0.25.0 的 `visual-v2`
   同樣是第 2 版，但會提出更新 premium 的模型及 effort。相符只證明內容相同。
2. 客製政策若回傳 `baseline-unavailable`，不會產生可套用的計畫。能從原提案或版本紀錄
   確認舊預設時，才加上例如 `"baseline_id":"initial-v1"`。工具只核對支援的 ID 和
   結構版本。來源不明時用 `inspect`、`defaults` 與 `compare` 人工評估，保留未決選項。
   `compare` 只分類 `local-only`、`candidate-only`、`same-change`、`conflict`，
   語意涵蓋、採納與啟用仍為 `unknown`。
3. 核對 `differences` 的 `propose` 與 `keep-project`，再看完整的 `plan.proposed`。
   工具保留客製任務、刻意移除的舊任務、供應商設定及 `extensions`。模型與 effort
   成對保留。共用同一 tier 的自訂任務也會受該 tier 的更新影響。若要調整提案，
   請以選定的 `proposed` 重新 `plan`。`unchanged` 表示沒有可提議的變更。
   若客製選型和新版預設使兩個 tier 共用同一模型，工具回傳 `conflict`，保留
   `differences`，並在 `conflicts` 列出模型和衝突的 tier。此時沒有可套用的計畫，
   請確認各 tier 使用不同模型，將完整政策交給 `plan`。
4. 明確同意後，將原 `plan` 與 `plan_sha256` 交給管理工具的 `apply`。
   檔案或目錄位置變動後重新預覽。若仍有安裝或設定轉換的維護標記，工具會停止
   產生及套用計畫。保留標記，先完成該次復原。若 lock 已將政策列為 `project_inputs`，
   先由專案決定如何處理該保護，管理工具不會撤銷它或改寫 lock。
5. 用 `inspect` 讀回，再以 `resolve` 或 `route-resolve` 確認實際任務、模型與 effort。
   另行合併 native 設定時，保留 hooks、permissions、plugins、MCP 與其他 env。
   premium 仍需另行授權，並從新工作階段核對實際呼叫。

0.25.0 的舊工具只支援手動比對。若沒有 `migration-plan`，用原版
`inspect`、`compare`、`plan`、`apply` 辦理，勿混用不同版本的引擎檔案。

### 專案目錄更名與舊版相容

`.ai/project/` 儲存專案維護的 AI 設定、選擇、資源與登錄。它和框架管理的
`.ai/core/` 分開；目錄名稱表達管理歸屬，registry 保留內容來源與整合證據。
共用目錄遷移同時處理已登記的 sub-agents 與 skills；技能的多檔投影與
客製協調規則見[專案 skill 管理](skill-management.md)。

新專案使用 `.ai/project/`。既有安裝仍在舊目錄時，依
[安裝升級程序](installation.md) 檢視並套用同一次升級中的目錄遷移。
管理工具可讀取舊目錄以供遷移及核對，現行角色的政策入口使用 `.ai/project/`。
兩個目錄同時存在時，即使內容相同也停止，須先由專案釐清唯一來源。
舊版 v3 role policy 路徑及既有 23、25、26、27 檔 engine closure 保留讀取相容性，
執行仍須提供目前完整且驗證過的 engine pin。

只執行目錄遷移時，先停止會修改專案設定、角色與安裝的其他工具：

1. 用 `layout-inspect` 核對舊目錄、lock 與完整清單。
2. 用 `layout-plan` 取得完整前後雜湊及修改清單，保留回傳的 plan 與 plan_sha256。
3. 檢視後將原 plan 原封不動傳入 `layout-apply`；有外部修改時重新評估，不覆寫。
4. 用 `registry-inspect`、`route-resolve` 及安裝檢查讀回實際結果。

遷移以目錄 rename 保留未知檔案、二進位內容與空目錄，只修改已登錄原稿與其
完全相符的 project runtime 投影中的舊路徑，並同步 registry member hashes。
模型選擇、extensions、來源引用、baseline、路由與採納紀錄保留。未登錄的
native entry 不改寫；若它自行引用舊路徑，由該資源的 owner 另行處理。

安裝輸入不能只搬檔案：遷移透過正式 lock reader/serializer 將已驗證的
`project_inputs` 路徑與相關雜湊改成新位置，記錄實際執行 engine，最後發布 lock。
既有 candidate、selection、inventory 與 managed members 保持一致，沒有升級
已安裝 skill 或接管 framework runtime entry。其他原已漂移的 project input
不會被順便重新接受。若 desired binding 的 authority 位於舊目錄，遷移會拒絕；
這需要另行規劃安裝選擇的變更，不能以目錄搬移偷偷改寫已接受的 authority。

遷移是可續作的多檔操作，並非跨檔原子交易。復原資料只放在
`.ai/local/project-layout-plan.json` 與 `project-layout-complete.json`，不作資源所有權
或採納紀錄；保留原 plan，檢查 `interrupted` 回傳後才能明確續作。已完成重播只
接受仍相符的 after-state，不能重新取得使用者後續修改的所有權。參與的新工具
共用安裝 writer lock；舊版 `.writer` guard 也會阻擋搬移。外部編輯器的並行修改
仍須由 caller 停止。舊版程式本身不會因搬移取得新路徑支援，後續操作須使用新 engine。

後續安裝的 `plan` 仍會驗證作用位置的收據。若曾重新命名目錄，或是在沒有安裝 lock
時完成搬移，先核對[收據與目前狀態](recovery.md#規劃時遇到舊目錄搬移收據)，保留原件和後續編輯。

## 資源登記與標籤

Sub-agents 與 [skills](skill-management.md) 使用獨立 registry，沿用相同的
來源、比較與明確路由概念；前者投影單一 native entry，後者明列多檔 mapping。
正式 reader/writer 是 pinned engine 的 `distribution.subagent_registry`，不是單純放置
一份沒人使用的標籤文件。未登記 custom 仍受原安裝器保護，不需先補登記才能保留。

Registry 的 `roles` 以專案 ID 索引，每筆包括：

- `origin`：`project-authored`、`project-derived` 或 `unknown`；搭配 `source_ref`。
- `intent`、`acceptance` 與 `capabilities`：客製意圖、既有驗收引用、明確能力標籤。
- `members`：相對 package root 的每個原稿／參考資源及 SHA-256。
- `baseline`：來源 `ref` 與 `files` 的 UTF-8 原始快照；可為 null。缺 base 明示未知。
- `projections`：每個 adapter 的原稿 `source` 與 `runtime_id`。檔案內 `name` 必須相符。
- `integration`：`candidate_ref`、`coverage`、`status`、`evidence_ref`、`decision_ref`。

`routes` 以 `purpose → adapter` 指向 `{kind, id, decision_ref, expected_sha256}`。
Project route 的 ID 是 registry role ID，`expected_sha256` 為 null；framework route
使用 canonical role ID 與已選定 runtime bytes 的 hash。Framework route 必須讀回
真正 lock ownership、runtime entry 與整個角色資源閉包，尚未安裝或漂移就停止。

| 顯示情境 | 來源與判讀 |
| --- | --- |
| 使用者自建 | project-authored 原稿；來源引用是專案聲明，工具不重建作者身分 |
| 使用者修改 | baseline 與實際 local tree 不同；缺 base 時回報 unknown，不猜測 |
| Framework 已整合客製需求 | coverage=covered、status=adopted，且附候選、驗證及 owner 決策引用；顯示帶 evidence reference 的標籤 |
| 已寫入／已安裝 | 實際 bytes 與 project registry／framework lock 相符 |
| Runtime 已發現／已啟用 | 需要另外觀察；以上欄位均不證明這件事 |

工具不驗證引用中的語意結論或人類同意，因此回傳 `evidence_verified: false`。
「已整合」可與「本地仍保留客製路由」同時成立。不要把自行填寫 coverage 當作
驗收；caller 必須用客製意圖與 AC 核對候選，並沿用真實 owner 決策。

## 原稿與 runtime entry 的更新

`files` 是以完整專案相對路徑為 key、UTF-8 原稿文字為 value 的物件，只接受
所選 `.ai/project/sub-agents/<id>/` 內已宣告 members。未提供的 member 從目前
原稿讀取並驗 hash。投影直接複製選定原稿，不自行放寬 tools／sandbox／model。

初次接管既有 runtime entry，即使 bytes 一樣，也要在 `adopt` 明確列出
`{".codex/agents/<id>.toml": "<current-sha256>"}`。已登記檔案被外部修改時，
重新接受它也需相同的明確 preimage。這只取得 project manager 的更新範圍；
任何真正 lock-owned path 都拒絕，不因標籤變成可覆寫。

換 runtime 名稱時，同時修改原稿中的 name 和 binding.runtime_id，並在 `detach`
列出原登記 entry 路徑。工具只移除 bytes 仍完全相符且已退出新投影集合的舊 entry。
未登記檔案不刪除；取消登記／切換路由也保留所有 custom authoring 與 baseline。
若保留 entry、只改 route，native 工具仍可能列出兩者，caller 必須使用明確路由。

Plan 綁定 registry、framework lock、每個檔案的前後 hash。Apply 先完整檢查，
再寫原稿與新 entry、執行明確 detach，最後寫 registry。這是多檔可續作操作，
不宣稱跨檔 atomic transaction。中斷會回報 `interrupted`、`changed: true` 與
已寫路徑；保留 exact plan 後明確重試。每筆只能處於原 preimage 或已接受 after
bytes，其他修改會阻擋。程序強制終止可能留下 `.json.writer`；先確認 writer
已停止，再由 owner 處理 guard。外部 writer 不遵守 guard 的競爭仍須避免。
Registry 已發布完成後，重播只接受所有 after bytes 仍相符；已解除登記的舊 entry
若重新出現，即使與原 bytes 一樣也阻擋，不重新取得所有權或再次刪除。

## 新版 framework 出現重疊角色時

向 `role-compare` 提供每個候選的 `{id, ref, capabilities, files, runtime_paths}`。
`files` 使用與 baseline/local 相同的 package-relative 名稱。相同 ID、能力標籤或
runtime path 只表示要比較的候選；工具不從文字近似推導語意等效。未知 entry 的
名稱碰撞也會回報，即使沒有對應的已登記能力。

1. **保留客製**：維持目前 route，暫不選取會撞名的 framework role。
2. **共存分流**：選定唯一名稱，例如 `team-reviewer`，更新原稿 name／binding，
   以 registry-plan/apply 明確 detach 原 project entry；再交原 installer 安裝
   framework role。以 purpose route 決定每個任務用哪一個。
3. **採用 framework**：保留客製原稿與證據，明確 detach 舊 project entry，設定
   framework route 的精確預期 hash，再執行原安裝流程。安裝尚未完成時 resolver
   回報 pending，不能以 metadata 宣稱已切換成功。

Managed 檔案若已直接改動，inspect 會顯示 managed-drift。可先在 project package
保存客製內容／意圖，但本管理器不改 managed path。必須由原安裝／恢復 owner
取得可驗證的舊 baseline，依支援程序恢復或處置；不能改 lock hash 消除漂移。

本來源 repo 已選用 registry：7 個 project roles、20 份原稿／參考資源、8 個
runtime entries；原有 runtime 名稱保留，避免把本次資源治理當作 native discovery
遷移。未來自我安裝選中同名 framework roles 時，仍須先選上述共存／採用操作。
這保留原本 unowned-collision 保護，並提供可執行的解決路徑。比較及安裝
須使用實際取得並驗證的固定 artifact；版本名稱不能代替 catalog、engine pin 與檔案雜湊。
