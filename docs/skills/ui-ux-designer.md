# ui-ux-designer 使用說明

[英文原文](../../src/skills/ui-ux-designer/SKILL.md) · [繁中譯本](translations/ui-ux-designer.md)

[回 Skill 目錄](README.md) · [安裝與選取](../installation.md) · [知識選配](../knowledge-packages.md)

來源版本 `0.1.0`。適用於桌面與行動瀏覽器中的網站。使用前確認下載的 catalog
包含此 ID 且已明確選裝。它不在預設組合中，不依賴其他 skill、知識包、設計工具
或瀏覽器。採用 prefixed 命名時，選單顯示 `aicf-ui-ux-designer`。

## 尚未做出畫面時

> 使用 `ui-ux-designer design`。住戶管理兩個地址，想替其中一處報修。相片選填。
> 服務可以立即收件，師傅到訪時間稍後才知道。請畫出桌面與窄版的關鍵畫面，
> 說明送出後去哪裡確認，並準備一個不提示按鈕的使用者任務。

提供使用者目標、起點、已知限制，有現成用語或元件也一起提供。預期取得
旅程、畫面配置、狀態變化、可恢復的操作、待決取捨及無提示驗收任務。
例如「已收到報修」與「已排定到訪」應有可分辨的結果。若只想處理一個
對話框，可以只指定它及相關狀態。

## 已有畫面或流程時

> 使用 `ui-ux-designer review`。以下是住戶收到「完成」提示的手機畫面。
> 他需要確認報修地址和到訪時間。請依影響排列問題，分清可見事實、
> 可能誤解及還需怎麼確認。

可提供截圖、文字線框、原型或操作紀錄。輸出包含觸發位置、受影響的任務、
證據、改善選項和重驗方法。單張截圖無法證實重整後資料、鍵盤操作或使用者理解度。
審查不改動受評畫面。

## 分工與來源

這是由 Agent 閱讀指引執行的能力。設計者提出可觀察的互動及工程限制帶來的取捨。
產品負責人確認規則，工程團隊決定實作機制，測試設計者規劃驗證案例，
使用者與產品負責人判斷是否可接受。需要儲存設計時另依專案的文件與寫入規則。

- [Skill 入口](../../src/skills/ui-ux-designer/SKILL.md)與[套件宣告](../../src/skills/ui-ux-designer/skill-package.yaml)
- [設計](../../src/skills/ui-ux-designer/references/design.md)與[審查](../../src/skills/ui-ux-designer/references/review.md)
- [報修旅程的設計取捨](../../src/skills/ui-ux-designer/references/trade-offs.md)
