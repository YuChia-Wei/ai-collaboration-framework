# Rust 開發與驗證

[手冊首頁](README.md) · [知識選配](knowledge-packages.md) · [英文知識包](../src/knowledge/rust/README.md)

目前來源提供獨立的 `rust@0.1.0`。只閱讀時可單選 `"knowledge": ["rust"]`。
需要實作時另選 [code-implementer](skills/code-implementer.md)。原本使用 .NET 的專案可以維持原選擇，
不會帶入 Rust 指引、範例或工具。這個套件沒有預設應用框架、資料庫或執行器。

## 從問題選主題

| 遇到的疑問 | 先查什麼 |
| --- | --- |
| 簽章看起來安全，仍可能提早提交或重做一次嗎 | [語言與契約](../src/knowledge/rust/language.md)說明可見性、型別、交易責任、錯誤、文字與數值邊界。 |
| 舊視窗關掉後，為何新的畫面仍可能收到上次的結果 | [生命週期與效果](../src/knowledge/rust/lifetimes.md)區分所有權、快照、背景工作、回呼與外部介面責任。 |
| 工作區通過，單獨建置出貨元件卻失敗 | [Cargo 檢查](../src/knowledge/rust/cargo.md)整理成員、功能、建置目標與實際執行範圍。 |

## 離線重驗

要實際執行才需要支援 2024 edition 的本機工具鏈與連結器。先選一個空白、可拋棄的工作位置，核對快取與建置輸出。兩組例子都只用本機內容。

1. 將[三個檢查](../src/knowledge/rust/examples/behavior.md)複製為 `behavior.md`，執行 `rustdoc --edition 2024 --test behavior.md`。預期三個案例通過。每次從原文複製一份，只改一處，再執行同一檢查。各次應有兩個通過、一個在指定斷言失敗。
2. 照[工作區範例](../src/knowledge/rust/examples/features.md)建立七個檔案，依序測試整個工作區、查功能來源，再單獨檢查 `exporter`。確認失敗位置是被條件排除的 `shared::title`。補上該成員的功能宣告後，重驗單一成員與整體。

| 改寫 | 對應案例要抓到的缺陷 |
| --- | --- |
| 把讀取錯誤回成查無 | 讀取結果未知，無法判定先前操作是否完成。 |
| 以 Unicode 純量值數量代替約定的 UTF-16 單位 | 含補充字元和組合符號的文字在臨界值被錯誤放行。 |
| 只比畫面顯示的鍵值 | 即使舊畫面仍活著，過期的完成通知也不能套用到同名的新畫面。 |

這些例子驗證指定的判斷與建置組合。要證明產品行為，另需從實際入口執行。[測試專區](testing.md)說明跨實作比對、故障注入和量測證據的界線，可按需獨立選用。

## 綁定範例

以下是 `bindings` 內的一筆資料。已選用 `rust` 與 [code-reviewer](skills/code-reviewer.md) 時，可用它讓 `src/` 底下 Rust 原始檔的程式審查讀取生命週期主題。

```json
{
  "id": "rust-callback-review",
  "package": "rust",
  "resources": ["member:lifetimes.md"],
  "use_as": "knowledge",
  "selector": {
    "capabilities": ["review"],
    "operations": ["review"],
    "path_prefixes": ["src"],
    "technology_profile": "rust",
    "file_types": ["rs"],
    "execution_modes": ["direct"]
  },
  "authorities": [],
  "required_rule_ids": [],
  "required_for_coverage": false
}
```

實作時套用[導覽規則](knowledge-packages.md#依選擇配置-skill-參考)。設計或審查要有對應的綁定。
每個主題各自核對。上例沒有授權讀取其他主題。確認專案採用的技術、操作、路徑與檔案類型，
保留原有規範與執行限制。安裝時不會執行範例、下載 SDK 或改動專案的建置選項。
