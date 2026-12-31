# ai-context-init 使用說明

[英文原文](../../src/skills/ai-context-init/SKILL.md) · [繁中譯本](translations/ai-context-init.md)

[回 Skill 目錄](README.md) · [安裝](../installation.md) · [知識選配](../knowledge-packages.md)

本頁對應來源版本 `ai-context-init@0.2.9`。請從目標專案核對實際安裝的版本和資源，
手冊更新不會改變既有安裝或已初始化的文件。

## 目的與完成點

這個 skill 協助團隊建立最小可用的 AI 協作起點：知道專案在做什麼、
可以修改什麼、依據在哪裡、如何驗證，以及如何開始下一個有限任務。

入口、必要背景與規則、實際指令狀態及下一步指引可理解後，初始化就結束。
未知事實可以明確保留；不會接著執行第一個開發任務或持續管理專案。

| 操作 | 用途 | 界線 |
| --- | --- | --- |
| `initialize` | 辨識既有內容，補齊缺少的協作入口、基線、背景引用及起步指引 | 不制定產品策略、不設計完整團隊制度、不覆寫既有規則 |
| `refresh` | 更新指定文件中的事實、指令、連結與導覽 | 不因新版範本而重設政策、產品範圍、文件責任或 precedence |

這是指令型 skill，沒有同名 CLI，也不是 framework 安裝器。Agent 使用
已授權的一般檔案工具完成文件工作；不需要工程知識包或其他 skill。

## 安裝與開始

可只選 `ai-context-init`，或選 `project-initialization@0.1.0` preset。
這個 preset 選取 init 與 Codex／Claude adapters，knowledge 為空。
Preset 版本與其中 skill 的版本是不同欄位，請查實際 catalog。
使用 prefixed 命名時，runtime 名稱為 `aicf-ai-context-init`。

安裝只放入方法與範本，不自動建立根目錄文件。先完成
[安裝與 inspect](../installation.md)，再向 agent 指定初始化。

```text
請用已安裝的 ai-context-init initialize，為 <專案絕對路徑> 建立最小協作起點。
可修改根目錄 AGENTS.md、必要的 runtime 入口與專案文件；不得改應用程式碼、
CI、Git 歷史、安裝選擇或 managed framework 檔案。
先沿用現有產品說明、CONTRIBUTING、架構與規則，不建立重複權威。
在缺少時補上協作基線與第一次任務指南；產品目的只能取自我提供的資料或
已有文件，未知處明確標示。完成後回報檔案、引入的起始條款與實際檢查。
這次不執行第一次開發任務，也不提交或推送 Git。
```

已有明確初始化授權時，不需要每份文件再確認一次；真正無法由證據解決的
產品或權威決策才交回適合的 owner。只要求 root entry 時，也不會強迫建立
整組 `.dev` 文件。

## 根入口要留下什麼

每個專案都要能從根入口確認工作範圍、變更與交付權限、機密資料保護、
必要驗證和回報方式。把專案用途、限制、常用指令和閱讀時機放在事實區。
新入口預設以英文撰寫，專案已指定正式語言時沿用其選擇。需要繁中譯本時，
等正式版定稿後再對齊結構與規範。新建的 Claude 入口只匯入正式檔。

| 專案現況 | 根入口怎麼寫 |
| --- | --- |
| 小型函式庫，只有 README 說明用途和測試方式 | 連到 README 的實際段落，列出原始碼、測試位置和必要指令。不另建角色登錄、公開工作項目或交接流程。 |
| 團隊已採用委派、公開需求與工作紀錄 | 在「委派前」「送出 PR 前」「交接時」分別連到團隊的模型與費用政策、公開內容規則和紀錄使用說明。私有紀錄與授權歷程不放進公開文件。 |
| 只允許寫根入口，且缺少已選用機制的說明 | 在入口內補齊適用的規則與例外。缺少必要決策或權限就指出受影響的操作，不虛構路徑或啟用工具。 |

例如，若 README 明列 Python 3.13 和測試命令，且已確認相對連結，
事實區可以這樣寫。版本、路徑和命令都要換成專案實際值。

```markdown
- 修改 `src/` 後，依[測試說明](README.md#tests)在專案根目錄使用
  Python 3.13 執行 `python -m unittest discover -s tests`。目前只確認
  文件有列出此命令，尚未執行。
```

[依任務選讀規則](../../src/skills/ai-context-init/references/initialize.md#add-routes-only-where-applicable)
供初始化時查找條文。交付前要從根入口逐一確認連結抵達實際文件與段落，
不要把範本連結當作專案規範。團隊允許委派也不代表已採用角色登錄。

## 如何判斷知識是否可用

1. **選取內容**。看實際 selection 的 `skills`、`knowledge`、`adapters`
   和 `bindings`。`expanded_from` 只記錄起點。目前 `knowledge` 預設選取
   ADR 和 Lesson 撰寫技能，和 `complete` 一樣都沒有預選知識套件或 init。
2. **安裝狀態**。核對目標的 lock、套件版本、實際資源和 runtime 入口。
   即使從相同 preset 展開，後續調整過的選取內容和安裝結果也可能不同。
3. **採用範圍**。依使用該知識的操作、適用的綁定、專案決策與例外判斷。
   例如，只供測試設計參考的資料，不會自動成為每次審查的強制規則。
   證據不足時標明限制，仍可完成與該知識無關的入口。初始化不更動任何綁定。

## 提供的入門資源

| 資源 | 如何使用 |
| --- | --- |
| 產品背景範本 | 整理目的、使用者、範圍／非目標、系統邊界、限制與目前階段；已有等效 README／PRD 就引用它 |
| 協作基線範本 | 補上工作意圖、授權、完成證據、適度審查與反思條款 |
| 選配協作條文 | 按任務選用委派與費用、角色登錄、公開需求、交接、工程檢查或安裝選擇的相關條文 |
| 第一次任務指南 | 依真實檔案改寫「只讀理解功能」及「完成已指定的小修改」兩個例子；不自動啟動任務 |
| 根目錄與導覽範本 | 保留必要的工作邊界，指出何時讀取哪些實際文件；連結存在不代表 runtime 已載入 |
| 可選技術盤點 | `project-config.template.yaml` 記錄技術事實、命令與文件位置；不重複整份產品背景，也不是 framework 設定契約 |

沒有既有慣例時，可以選擇以下布局；不會為了符合範例建立空資料夾：

```text
AGENTS.md
.dev/
  README.MD
  project-context.md
  project-config.yaml                 # 有需要才建立
  standards/ai-collaboration.md
  guides/first-task.md
```

已有 `CONTRIBUTING.md`、`docs/product-overview.md` 或其他布局時，沿用原位置。
沒有 .NET 或工程知識選擇，不會加入其特定規範。沒有安裝 specialist 時，
指南不能假裝它存在，也不會為了範例自動安裝。

## 責任分工與維護

建立導覽時，先從一條真實的使用歷程連到現行設計、案例、前置資料、執行入口和維運手冊。參考[專案文件與測試資料的分工](../testing.md)，既有規格與測試專案原地保留，無須建立空目錄。

- init 可以寫下已有證據的產品背景；需要制定產品方向、範圍或驗收時，
  交給產品 owner 與選定的需求／規格工作。
- init 可以補上缺少的協作起始條款；改變既有制度或解決政策衝突時，
  交給專案維護 owner，`ai-context-governance` 是已安裝時可選的路由。
- init 提供第一次任務指引；實作、審查與開發階段協調由後續另行選定的
  任務負責。這些責任分工不會增加必裝 skill 或強制工作流程。
- 重複 initialize 會檢查缺口；不會重新套版。refresh 保留客製規則、
  註解、語言與既有決策。新版模板值得採納的差異可另提維護建議。
- 初始化產出的文件由目標專案擁有。Framework 更新或移除 init 不會自動
  覆寫或刪除它們；不要把它們加入 managed package inventory。

```text
請用 ai-context-init refresh，只更新 AGENTS.md 的專案事實區及
<既有導覽文件> 的指令與連結。以目前 repository 的檔案為證據，
保留產品範圍、協作規則、客製區段與歷史。不要套用新版範本重寫文件。
```

文件中的授權與成本條款是行為指引，不是 sandbox 或計費限制器。
初始化完成、套件安裝成功、runtime 載入及 agent 實際遵守規則，仍是不同證據。

## Framework 更新後

refresh 核對實際 project 設定位置與用途，更新既有入口及索引的導覽。
starter 新增的模型政策或協作條文差異，交給現有維護 owner／governance
處理；不以重跑 initialize 自動採納。根目錄只導向已採納政策，模型對照
留在該政策。不存在或未採納的資源不可產生有效連結或規範宣稱。
操作結果分別列出事實刷新、待維護條文、保留的刻意差異及未解決決策。
完整原地更新順序見[安裝指引](../installation.md#升版後的協作入口對齊)。

## 權威參考

- [Skill 入口](../../src/skills/ai-context-init/SKILL.md)
- [版本、操作與資源宣告](../../src/skills/ai-context-init/skill-package.yaml)
- [初始化與 refresh 方法](../../src/skills/ai-context-init/references/initialize.md)
- [專案結構與文件分工](../../src/skills/ai-context-init/references/project-structure.md)
- [產品背景範本](../../src/skills/ai-context-init/templates/project-context.md)
- [協作基線範本](../../src/skills/ai-context-init/templates/ai-collaboration.md)
- [選配協作條文](../../src/skills/ai-context-init/templates/collaboration-topics.md)
- [第一次任務指南範本](../../src/skills/ai-context-init/templates/first-task.md)
- [AGENTS 範本](../../src/skills/ai-context-init/templates/public-root/AGENTS.md)
- [技術盤點範本](../../src/skills/ai-context-init/templates/project-config.template.yaml)

來源連結供核對；實際執行應讀取所安裝套件中的對應資源。

## 公開需求內容的強制界線

公開 Epic／Feature／User Story／Issue 必須能獨立說明需求與驗收；PR 描述、
留言與 review 討論適用相同界線，可保留問題、行為變更、驗證／審查結果與
限制。執行授權與交接必須使用 workflow 機制，不得存入 Issue 或 PR。功能盤點、
設計討論、相依及已完成／待完成／延後的功能摘要可以保留；產品本身的
權限或審核行為仍可作為需求。依內容用途判斷，不使用關鍵字黑名單。
workflow 不可用時如實回報，不能改存 Issue／PR 或宣稱已轉移紀錄。這是來源
指令契約；不代表現有安裝已升級、模型行為已驗收或已發布套件。
