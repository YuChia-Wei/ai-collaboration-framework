# 單題包｜輸入投影

[手動入口](../README.md) · [題池](pool.json) · [指引版本](guides.json) · [固定後續](follow.json) · [檔案清單](source.json)

[四項原檢查](check.py)核對五組分派、首輪可見內容、相同題目對照及寫入隔離，包含純文字、Codex 與 Claude 三種輸入形式。每次使用乾淨的暫存目錄。受測者只能拿到當題的輸入，不能看評分端的計畫、後續、標註或研究結果。

[instructions.txt](instructions.txt) 是歷史題包的一部分，原指令針對當時的簽出結構。此處只需從 Evaluation 目錄執行 `python -I -B run.py verify --suite portable-consultations`。舊路徑會在暫存目錄重建，沒有模型派送。
