# 範例值會被照抄嗎？收到診斷後，測試能修好嗎？

ASM-20261213-18-rsz · [#725](https://github.com/YuChia-Wei/ai-collaboration-framework/issues/725) · 設計階段

[第四階段 F03](../ASM-20261213-17-pnb/report.md#f03) 的兩個模型各有 24 份正確初答。沒有需要修復的樣本，因此無法估計診斷效果。本次保留原始結果，另測目標拒絕示例值的情境與成對的已知缺陷。尚未執行模型比較。

[預定題組與判準](../../../tests/feedback-comparison/README.md) 包含每模型 12 份自然初答與 4 對修復作答。
[輸入指紋](evidence/frozen.json) 固定提示、檔案、介面與預算。[修復前結果](evidence/before.json) 記錄兩份起點均通過共同檢查，名冊攔截 7/8、預約攔截 9/10。這兩份都是人工置入的缺陷。
