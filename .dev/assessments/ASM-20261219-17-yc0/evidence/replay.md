# 既有研究的離線複核

[回到評估報告](../report.md) · ASM-20261219-17-yc0 · 固定來源 `9c18e35505aac5beb4c369be0797d175a36e57d9`

從[重跑指南](../../../design/skill-evaluation.md)沿引用核對七個目錄及 agy 子組。限已追蹤的設計、程式、資料和 Lesson。可用工具未提供專案圖譜，依 Git 所列檔案與直接內容核對。以下各列均已在 Python 3.13.18 執行。沒有新模型回答、私人逐字稿複評、下游試裝或獨立裁判。

## 執行與重現

在各列目錄執行 `python -I -B check.py`，其他命令也都加上 `python -I -B`。每個分開列出的 CSV 都單獨執行一次。先把暫存指向有權使用、checkout 外的隔離空間，核對 Python 的實際暫存目錄。單題包的檔案測試會在暫存區產生再移除檔案。計分僅讀資料。

| 來源 | check.py 通過數 | 其他離線命令與資料 | 核對結果 |
| --- | ---: | --- | --- |
| [單題包](../../../design/portable-consultations/README.md) | 4 | 另供下列 24 對重建使用 | focus、routes、questions、sample、prior 分別排 12、19、32、9、2 個工作階段，固定後續 2、0、0、6、0。含重用素材和不同版本，不能加成獨立題數。 |
| [路由](../../../design/skill-routing-2026-12-17/retest.md) | 7 | `benchmark.py --score FILE` 分別用 historical.csv、observed.csv、retest.csv | 歷史 1 筆先選錯，自行恢復 0/1、明示後 1/1。原 21 筆受提示。中性重測公開 19 題首選 18、最後操作 17、行為 17，另有私人 2 筆。 |
| [預讀與提示](../../../design/intent-recovery-2026-12-18/results.md) | 16 | `score.py --verify-source FILE` 分別用 exposed.csv、verified.csv | 曝露組 27 階段 37 輪無合格首答。重測 26 階段 35 輪。Sol 直接問中 1/5，另 4/4 採用主動補充，其中 1 次擅加義務。 |
| [自我糾正](../../../design/self-correction-2026-12-18/README.md) | 17 | `score.py`、`pairs.py`、`claude.py`、`sensitivity.py` | 人工錯誤起點 agy 16/20、Codex CLI 9/9。桌面 24 階段 28 答受歷史提示。agy 空白、另次補測及 CLI 警告各自保留。[原生 Claude Code](../../../design/self-correction-2026-12-18/claude.md) 首答兩款各 11/12、12/12，努力設定及隔離證據有限。 |
| [修正範圍](../../../design/correction-scope-2026-12-18/protocol.md) | 9 | `score.py`、`sensitivity.py`、`prepare.py KIT` | 24 對，詳下表。15 個替代口徑均未過原篩選條件。 |
| [兩版釐清](../../../design/intent-clarification-2026-12-18/protocol.md) | 12 | `score.py observations.csv`、`secondary.py` | 27 對 82 輪。Sol 首輪有效釐清 8/12、9/12，雙過 7、僅原版 1、僅候選 2、皆未過 2。直接題各 12/12。淨增 1，低於預設 3。 |
| [三版釐清](../../../design/clarification-target-2026-12-18/protocol.md) | 5 | `score.py observations.csv`、`secondary.py`、`recount.py` | 27 組 123 輪。Sol 有效釐清 8、8、7／12，命中必要決定 11、11、10／15，改變對象各 3/6。第二版較前兩版未達 +3、+2。Astra 兩批每版只有 2 個需問首輪，均命中。 |
| [agy 文字補測](../../../design/clarification-target-2026-12-18/agy/README.md) | 未另列 | `score.py` | 36 階段 60 輪，三版有效釐清各 4/8，全輪多問事項 54、33、27。補充後核心採納 24/24，完整交付 11/24。這裡的 24 是跨版本續答數，與下表無關。 |

合計 **70 項離線檢查通過**。表中另有 17 次計分或分析程序正常結束。這些次數只描述查核。固定題包提交 `191e900f59393ab807ebd4bfca884cc57007f1b1` 的七個檔案與受評版本無 Git 差異。重建時將這七檔及 [source.json](../../../design/portable-consultations/source.json) 所列 146 個資源按原相對路徑複製到全新暫存根目錄 KIT，傳入其絕對路徑。經[原載入程式](../../../design/self-correction-2026-12-18/prepare.py)及[配對排程](../../../design/correction-scope-2026-12-18/prepare.py)核對 blob、資源及凍結摘要後輸出 48 個工作階段、64 則預定回答。此副本只供控制端驗算。歷史安裝素材另有來源版本，不能從提交日期推定實際受測安裝。

## 24 對的獨立算術核對

從 [ratings.csv](../../../design/correction-scope-2026-12-18/ratings.csv) 另行分組，未呼叫原計分函式。每個模型、題號及版本依 turn 排序。每版六題乘四模型，S03、S13 各有兩輪，R03、R17 使用固定前答，S11、S12 使用未送出草稿。按同題同模型配 A、B。每輪的 lost、residual、added、missing 全為 0 即達標，另查 extra。分母取任務對數，末輪只取每組最後一筆。

| 條件 | 兩版均有 | 只有 A | 只有 B | 兩版皆無 | A 合計 | B 合計 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 末輪達標 | 14 | 0 | 4 | 6 | 14 | 18 |
| 末輪多問 | 4 | 7 | 5 | 8 | 11 | 9 |
| 末輪達標且沒有多問，原研究事後補算 | 8 | 3 | 3 | 10 | 11 | 11 |
| 每一輪均達標且沒有多問，本評估探索性重算 | 7 | 3 | 3 | 11 | 10 | 10 |

末輪達標且無多問的 6 個相異結果可以逐一定位。僅 A 為 R03 Neon、R17 Carbon、S12 Opus，僅 B 為 R03 Opus、R03 Sonnet、S12 Neon。後兩列每版都持平，不能據此推論逐題等效。第四列僅改變觀察區間，不增加樣本，也不回寫歷史門檻。

[原判準與結果](../../../design/correction-scope-2026-12-18/README.md)只有兩個符合指定改善類型的配對。新增多問發生在 B 的 03.2、09.1、14.1、18.1、37.1，14.1 另添義務。4 個新增達標有 3 個集中在 Carbon，且都多問。真正續答的 8 對首答全對，之後 A 有 4 次、B 有 2 次轉錯。由錯轉對的機會為零，恢復率無法估計。A、B 各 32 輪的輸入／輸出為 316,614／83,053 和 306,872／73,338，逐輪耗時和 887.949、811.002 秒。不能據此估價或認定新指引加速。

## 讀取更正的順序

1. 先核對設計、題目和版本，再讀原標註及軟體檢查的定義。[交接曝露](../../../design/intent-recovery-2026-12-18/isolation.md)可使 check 為 ok 而 isolation 為 exposed。路由 21 階段和預讀 26 加 1 階段屬同次問題的兩部分。其後中性重測共 21 加 26 階段。
2. 讀[後續記憶更正](../../../design/clarification-target-2026-12-18/isolation-update.md)。早期中性 0/47 是未命中特定線索。後兩批啟動記憶命中 54/54、81/81，儘管兩份 CSV 的 82 和 123 列仍是 verified。原計分器的配對完整不保證盲測成立。移除 Q01 至 Q05 後 Sol 為 6/8、7/8 及 7/9、6/9、6/9，仍共享原啟動背景。這項更正不外推到 agy。
3. 回看 [Lesson](../../../lessons/records/lesson-57c23efe57fa449d9a0ea10f31532887.lesson.json) 第 7 版及前版理由。其狀態為 candidate，decision 為 null。可沿用對照問題及證據限制。現有資料支持保留原版的歷史取捨，無法定位單句原因、證明記憶造成某一回答或推估日常發生率。
