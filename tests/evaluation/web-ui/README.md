# Web UI/UX｜從介面設計到合成狀態測試

[手動測試目錄](../README.md) · [報名流程與故障紀錄](club-registration/README.md) · [原設計與分工](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/web-ui-2026-12-12/README.md)

## 曾經試用過的 Skill

[PR #695](https://github.com/YuChia-Wei/ai-collaboration-framework/pull/695) 記錄了 `ui-ux-designer` 的兩個操作。模型直接讀來源指引，在同一個家長替兩名孩子報名社團的情境下試用。這是一次個案，不能當作兩個獨立試驗。

| 操作 | 既有輸入 | 留存的觀察 |
| --- | --- | --- |
| design | 家長須分別確認孩子與社團的申請 | 保留孩子和社團的身分，區分收件及取得名額。結果不明時先查申請。 |
| review | 只有完成符號及回首頁的結果線框 | 指出缺少對象、名額狀態與找回申請入口。鍵盤行為、實際讀回及家長能否無提示完成仍待驗證。 |

[PR #696](https://github.com/YuChia-Wei/ai-collaboration-framework/pull/696) 延續同一旅程，記錄 `test-designer` 與 `slice-implementer` 交接後的[四次合成測試及五項故障](club-registration/README.md)。這次試用觀察 AI 能否把收件、拒絕和結果未知轉成可辨識錯誤的設計與程式。它沒有比較有無 Skill，也沒有觀察自然選型。重播只執行當時交付的合成程式，不能判定新版 Skill 的表現或單獨歸因給設計者。

## 手動重播

從 Evaluation 目錄執行 `python -I -B run.py replay --suite web-ui`，或在本目錄執行 `node club-registration/replay.cjs`。使用 Node.js 22 內建測試設施。每次套用一個故障，依[封存結果](club-registration/baseline.json)核對失敗的案例名稱，再還原程式核對內容。

[既有來源測試](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/tests/framework_next/test_contracts.py)另查 UI 技能能否單獨選用、設計與審查資源、入口及相依。這些檢查無法驗證家長是否看得懂報名結果。

## 設計素材與實測分開

以下整理自[五項現場案例](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/web-ui-2026-12-12/research.md)及[Web 互動驗證方法](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/web-ui-2026-12-12/web-testing.md)。[PR #694](https://github.com/YuChia-Wei/ai-collaboration-framework/pull/694) 明列當次為文件整理，未執行瀏覽器或使用者驗收，也未量測成本。

| 原情境 | 當時要辨識的問題 | 證據界線 |
| --- | --- | --- |
| 工作、任務與獨立命令頁 | 能否從物件找到動作、了解限制與找回結果 | [旅程與審查範例](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/web-ui-2026-12-12/ui-ux.md)不能代替無提示的使用者觀察。 |
| 編號選填卻漏存、日期與星期連動 | 核對畫面送出、重新讀取、重整、跨年及草稿與正式變更 | 直接呼叫 API 會略過表單綁定。日期計算與元件連動分開驗證。 |
| 下拉欄位位移及失焦 | 區分焦點、捲動、版面變動與等待 | 曾觀察位置變動，不能僅憑位移判定渲染慢。 |
| 對話框關閉及恢復 | 分開檢查背景、留白、拖曳、Esc、焦點還原及未存修改 | 背景關閉屬個別產品選擇。 |
| Playwright 操作與圖片 | 區分存圖、程式比對與模型實際讀圖 | 截圖數量不能代替圖片輸入量，沒有可引用的工具成本排名。 |

[五類測試邊界比較](https://github.com/YuChia-Wei/ai-collaboration-framework/blob/9c18e35505aac5beb4c369be0797d175a36e57d9/.dev/design/web-ui-2026-12-12/testing-responsibilities.md)另含 .NET 元件、MSBuild 與 OS、CLI、瀏覽器表單及負載。當時比較的是分工，沒有將每一類都執行一次。
