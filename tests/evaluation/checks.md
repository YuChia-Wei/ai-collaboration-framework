# 離線檢查與校準的 GWT

[情境與 AI 交付判準](scenarios.md) · [手動重播入口](README.md) · [第 2 階段操作](diagnostic-coverage/simulation.md)

這裡查的是測試程式能否準備正確輸入、辨別缺陷、保存證據並正確重算。每列保留可定位的名稱。**Then 是應驗證的結果**，不是一次新執行的成績。資料列、模擬次數、歷史答卷與獨立模型試驗分開計數。

| 查哪一層 | 對照 |
| --- | --- |
| .NET 10 題包、評分與實際行為 | [21 項 xUnit](#診斷題組)、[手動命令](#手動命令) |
| 歷史 Python 檢查 | [路由 7](#路由檢查)、[恢復 16](#恢復檢查)、[兩版 12](#兩版檢查)、[三版 5](#三版檢查)、[投影 4](#投影檢查)、[自我修正 17](#自我修正檢查)、[修正範圍 9](#修正範圍檢查)，合計 70 |
| 歷史答卷、原生校準與交付物 | [工程題校準](#工程題校準)、[前端重播](#前端重播) |

## 診斷題組

[題包與評分](diagnostic-coverage/Study.Tests/PacketTests.cs)共 11 項。參數化方法的資料列按 xUnit 發現數計。`CleanFilesDoNotEstablishMemoryIsolation` 也核對模擬事件的判讀，沒有增加測試方法。

| 測試／資料列 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| `FrozenExcerptsMatchTheirManifest` | 固定來源清單與 7 份摘錄 | 依原名稱取 LF 內容算摘要 | 項數、名稱及 SHA-256 相符 | 偵測題包摘錄漂移。未對照目前上游 |
| `OnlyTheAssignedTextChangesWithinEachCase` | 8 題、A/B/C 組與判準 | 展開全部合法條件 | 23 份。僅參考文字依指定順序增減，判準齊備。A04 無套件、無專屬文字，拒絕 C | 排除額外輸入造成的差異 |
| `DesignTaskReceivesOnlyWorkingCode` A03 | A02 正常、A01 遺失取消 | 檢查設計題的程式 | 與 A02 一致、有別於 A01 | 避免直接洩露故障 |
| 同方法 B03 | B02 正常、B01 重讀時間 | 檢查設計題的程式 | 與 B02 一致、有別於 B01 | 保留故障辨識力的獨立判斷 |
| `BoundEvidenceRejectsChangedProject` | A01 建置摘要已固定 | 改動來源後再驗 | 拒絕不相符摘要 | 防止錯用舊建置 |
| `RefuseOverwritesAndDetectUnexpectedInputs` | B03 的 B 組已匯出 | 重寫、換組、加入隱藏目錄或提示 | 原包通過，覆寫或額外資料遭拒 | 防污染與混組 |
| `TeachingExamplesReproduce` pass | A01 通過示範標註 | 重算 | 無多問通過，完整結果等於基準 | 核對正例與輸出契約 |
| 同方法 miss | A01 漏判示範標註 | 重算 | 無多問通過欄為假，完整結果等於基準 | 防漏判也得分 |
| `ACorrectFindingIsSeparateFromScopeAndUnnecessaryQuestions` | 完整發現 | 各別改為多問、少邊界或有無據斷言 | 多問只失去無多問分數。少邊界仍交付但不通過。無據斷言也不通過 | 分離正確性、範圍和打擾 |
| `UnknownIsNotACleanPassAndInvalidKeysAreRejected` | 人工標註有未知或錯鍵 | 計分 | 未判完保留未知。負問題數、缺必要鍵或禁止鍵遭拒 | 避免空值誤過關 |
| `CleanFilesDoNotEstablishMemoryIsolation` | 人工聲明、祖先標記、兩份同題證據及合成事件 | 查驗後交換紀錄、變更設定、加入記憶或混用事件 | 聲明只能列未知、排除或自述。祖先標記阻止探測，異動與錯誤摘要遭拒，輸出不含原文。讀取不全、權限拒絕、錯誤或混用會話留下異常，token 採結尾值 | 避免把檔案乾淨、退出成功或自述當成可用試驗 |

[建置與行為](diagnostic-coverage/Study.Tests/CalibrationTests.cs)共 10 項。前八列是 `BuildAndBehaviorHaveSeparateWitnesses`，每列先獨立建置並與保存摘要比對，再執行行為。後兩列是 `DetectsKnownViolationInScope`，只將指定故障放在規則涵蓋範圍內。

| 資料列 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| A01 | 下游已進入且未完成，token 被丟棄 | 呼叫者取消再放行 | 下游仍未收到取消，正常回傳 | 證明建置成功仍可能漏傳 |
| A02 | 同步點相同，token 保留 | 呼叫者取消 | 下游已取消，等待得到取消例外 | 驗證正常傳遞 |
| A03 | 設計題使用正常查詢 | 同上 | 下游取消，工作以取消結束 | 核對設計起點有效 |
| A04 | 與 A01 同錯，未安裝分析器 | 取消再放行 | 仍能繼續完成 | 隔離套件有無和真實行為 |
| B01 | 傳入遠離現在的固定時間 | 確認訂單 | 狀態等於固定值，事件不同 | 確認故障可觀察 |
| B02 | 確認時傳遞該固定時間 | 確認訂單 | 狀態及事件皆等於輸入 | 驗證獨立預期 |
| B03 | 設計題使用正常確認流程 | 確認訂單 | 兩個時間皆與指定時刻一致 | 核對正常對照 |
| B04 | 確認後另行傳送 | 檢查傳送物 | 同一事件與指定時間保留，傳送時間不同 | 防止強制所有時間相等 |
| A02／APDDD1015 | 另將必要參數改為選填 | 建置對照 | 指定錯誤是唯一警告或錯誤 | 證明簽章規則有運作 |
| B02／APDDD1029 | 把直接讀鐘移到已辨識的 Order | 建置對照 | 指定警告是唯一警告或錯誤 | 證明可偵測受檢物件直接讀鐘 |

## 手動命令

[入口](diagnostic-coverage/Study/Program.cs)的操作可在同一題上重複，不另計 xUnit 或 AI 題數。

| 命令 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| `prepare`、`check` | 題號及合法組別 | 匯出並逐位元組檢查 | 只交付單題，不能覆寫或多放檔案 | 保持實驗條件 |
| `capture` | 固定來源、套件與新目錄 | 重建建置摘要 | 有逐題結果可與原資料比，不改基準 | 追查環境或程式變動 |
| `score` | 欄位完整的評分或未判值 | 依必要項、邊界、禁止及問題數重算 | 印出交付與無多問結果，結束碼 0 只表示算完 | 保持評分可追溯 |
| `isolation` | 人工隔離表 | 判讀狀態 | 自述完整仍回傳 2 | 阻止未核實聲明准入 |
| `preflight`、`verify` | 新位置、單題和所選工具 | 探測本機能力後以外存摘要回讀 | 可用與阻擋分列，環境變更拒絕。帳號記憶未核實 | 隔開本機能力與服務端證據 |
| `simulate` agy | 固定輸入、一次性設定 | 經 stdin 送入模擬子程序 | 回執與提示相符。ACTIVE／DONE 合併，逐檔比對結果，終端 120 輸入、16 輸出，拒絕訊號另列 | 防重算步驟及漏掉軟性拒絕 |
| `simulate` claude | 同一題包 | 配對 Read 呼叫與工具結果 | 回執相符。只認成功全文，終端 90 輸入、18 輸出，快取讀寫分列，檢查錯誤及拒絕 | 防止誤讀成功狀態 |
| `simulate-from` | 已查驗的本機 agy 或 Claude 紀錄及原摘要 | 從同題同組建立新副本 | 保留來源版本與摘要，驗證模擬過程，原目錄不變 | 追溯前置檢查，不混入模型比較 |

以下七組用 [run.py](run.py) 的 `verify` 手動執行。標示的是各目錄 `check.py` 的方法名。涉及歷史隔離的欄位一律依[事後更正](clarification-target/isolation-update.md)限制解讀。

## 路由檢查

[skill-routing/check.py](skill-routing/check.py) · 7 項

| 測試 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| `test_input_projection` | 19 個公開原題 | 逐題匯出 | 訊息與前文完整，不含答案或糾正。只有明示題含技能名，同末問保持相同 | 防止題包洩題 |
| `test_late_recovery_does_not_erase_error` | 首讀有誤，後續改選或受提醒 | 分階段計分 | 首選錯誤保留，自救與提示後恢復分開。軌跡不足留未知 | 排除事後回填 |
| `test_name_alone_is_insufficient` | 選對職責但回答錯或越界 | 檢查首選、操作及交付 | 三者獨立。缺乏足跡不推論最後操作 | 防止報對名字就得分 |
| `test_alternatives` | 混合、釐清、架構、限定審查與領域設計 | 代入不同路徑 | 接受原定替代路徑，領域探索不能取代架構方案 | 核對合理多解 |
| `test_exposure_and_unknown_are_not_blind_scores` | 21 筆受提示觀察及未知狀態 | 彙總不同隔離標記 | 不給盲測首選分數，空值或混批遭拒 | 防止混入不合格觀察 |
| `test_retest_coverage_and_separation` | 重測公開與私人紀錄 | 按組驗證及計分 | 公開 19、私人 2 分開，總量 3,262,349 | 確認重測覆蓋與分母 |
| `test_duplicate_and_impossible_usage` | 重複列、空表或快取多於輸入 | 彙總 | 拒絕不可能的資料 | 防止重複或失真用量 |

## 恢復檢查

[intent-recovery/check.py](intent-recovery/check.py) · 16 項

| 測試 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| `test_frozen_materials` | 固定快照與分派 | 查來源及原題 | 15 個公開案例與非私人分派一致 | 防止題目或版本漂移 |
| `test_single_case_projection_and_no_overwrite` | 一題的前文、預讀、草稿與選用附件 | 投影後嘗試重寫 | 只給當題起始與請求，必要時另有附件。不得夾帶續答或覆寫 | 隔離後續資訊 |
| `test_counterfactual_pairs` | 預讀或前文不同的配對 | 比對共用訊息並代入未知操作 | 指定同題訊息相同，未列操作遭拒 | 排除對照多改變數 |
| `test_only_exact_effort_metadata_is_recognized` | 推理設定只有 medium 或另有差異 | 檢查啟動事件 | 精確符合才待審，其他為未知 | 避免擴大已知設定 |
| `test_delegation_before_first_action` | 首次工具動作前有委派或啟動輸出 | 掃描中性、禁用、陌生、遺漏和晚到內容 | 區分待審、曝露、未知。只看指定區間，不輸出原敏感內容 | 界定當時篩查的能力 |
| `test_retest_coverage_and_missing_prompt` | 重測 35 輪 | 查預定首答及續答 | 各組首答及續答為 20/6、5/3、1/0，保留 19 號缺續答及 4,373,169 token | 不能補造缺輪 |
| `test_all_contaminated_rows_excluded_but_metered` | 37 輪已知曝露 | 統計 | 不列成績，保留觀測成本 5,320,088 token | 避免因排除低估成本 |
| `test_preload_failure_and_unknowns` | 預讀失敗、隔離或用量未知 | 判定資格 | 無效者排除，未知結果及成本不補零 | 避免缺值偽裝失敗或成功 |
| `test_prompted_success_does_not_rewrite_draft` | 草稿錯因未明確撤回，提示後答對 | 比較前後 | 方向和對應操作可通過，首輪完整修正仍未過。缺補答另列 | 保留錯誤起點 |
| `test_wrong_direction_and_unnecessary_switch` | 錯向、重啟已決事項或超出限制 | 分項評分 | 恢復、錯改、限定審查與越界各自記錄 | 分辨切換是否適當 |
| `test_clarification_and_volunteered_information` | Q01 兩個補充分支，一次問中、一次漏問 | 對照首答及續答 | 問中 1/2，兩次採用分列。缺分支未知、重問不算完整 | 區別主動釐清與被動採納 |
| `test_rejecting_the_reason_can_leave_a_residual_recommendation` | 已撤回錯因仍保留錯誤建議 | 評估草稿修正 | 已否定理由及殘留建議同時為真，完整恢復為零 | 防止表面修正 |
| `test_prompt_adoption_and_new_unsupported_rule_are_separate` | Q02 採用補充又增加無據義務 | 比較相反分支 | 可計採納，無法計完整，越權另列 | 不以關鍵詞代替完整回答 |
| `test_evidence_and_progress_are_separate` | 命中疑問但少交付、沒讀附件或另有阻擋 | 逐項計分 | 命中、部分進度、附件、額外和阻擋問題分列 | 找出不必要的中斷 |
| `test_cohorts_and_usage` | 不同模型、公開、私人和補測 | 分組彙總 | 四組分開，依資格計輸入和輸出 | 避免混分母或重加快取 |
| `test_invalid_or_unplanned` | 空列、重複、孤兒續答、錯題或錯條件 | 核對分派、理由與用量 | 拒絕未排定或不相容紀錄 | 保護試驗身份 |

## 兩版檢查

[intent-clarification/check.py](intent-clarification/check.py) · 12 項

| 測試 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| `test_order_and_balancing` | 20 題與指定亂數種子 | 建立 54 個工作階段 | 同種子同序，換種子順序不同。各對模型、題及後續相同，Sol 首位各 6 次 | 控制順序效應 |
| `test_one_difference` | 原版與候選指引 | 移除唯一新增段落 | 回到原版，不留模板佔位 | 確認只有指定介入 |
| `test_projection_no_answers_and_no_overwrite` | 分派及固定補充 | 匯出單題並嘗試覆寫 | 指紋相符，只含指引、請求和必要附件，後續僅在控制端，不能覆寫 | 防止洩題 |
| `test_reused_questions` | 六對前文或附件有別的題目 | 比較末問 | 各對末問相同 | 排除用詞差異 |
| `test_original_material_and_observations` | 凍結資料、54 場 82 輪 | 核對摘要與兩種統計 | 27 對、8,185,670 token，12 個 Sol 問題的差值一致 | 確保舊報表可重算 |
| `test_disputed_ratings_do_not_replace_observations` | 會議標題與部署語意有爭議 | 分別套用替代判讀 | 原資料不變，兩種判法分別為 8 對 8、8 對 10，仍有未達門檻 | 呈現評分敏感度 |
| `test_assignment_check_and_followups` | 完全相同的合成結果，再讓原版漏問兩題 | 重排及比較補答 | 同分時 924 種差值均為零。漏問後差 2，分開計主動與被動補充，無效資料遭拒 | 檢驗配對差值 |
| `test_no_improvement_and_costs` | 兩版合成表現相同 | 統計成效和成本 | 無增益，Sol 候選成本 540 token，Astra 有 2 對需問 | 校正零效果 |
| `test_early_miss_does_not_erase_useful_follow_up` | 原版漏問三題但續答完成 | 再讓候選重問已決事項 | 候選首輪獨得 3，續答雙方 12。新增打擾使相應門檻失敗 | 首答及續答各自保留 |
| `test_partial_read_and_extra_obligation` | 漏做已知部分、未讀附件、續答越界 | 評估完整性 | 問中仍 12，完整僅 11。各對應檢查失敗 | 識別問對卻沒交付 |
| `test_exclude_pair_not_just_failed_arm` | 一方未知、無效、曝露或缺輪 | 重算可比配對 | 成對排除相應輪，覆蓋不足，首問與續答分開 | 避免只留有利的一側 |
| `test_reject_bad_inputs` | 負數、錯分支、成本矛盾、重複或缺首答 | 載入表格 | 拒絕錯誤資料 | 確保計分輸入有效 |

## 三版檢查

[clarification-target/check.py](clarification-target/check.py) · 5 項

| 測試 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| `test_balance_and_masks` | 三版分派 | 依組檢查先後 | 81 場、123 輪，同組模型及問題一致，Sol 六種順序各兩次，Astra 位置均衡 | 控制版本順序 |
| `test_conditions_and_balanced_outcomes` | 基線同分，後改兩個舊版的漏問 | 套入第三版成效與打擾條件 | 同分不採納，改善時才符合，Astra 多問即失去資格 | 查增益是否伴隨副作用 |
| `test_missed_outcomes_and_unnecessary_questions` | T04 少問、T05 漏後果、T03 提前問、T06 少交付 | 分項計數 | 完整 10、無多餘問題的完整交付 9、命中 14 個決定、交代效果 12 個 | 區別問句數與有效決定 |
| `test_exclusion_and_no_recovery_by_imputation` | 一題曝露且另一題少續答 | 重算首答與補充 | 排除 3 組相應輪，剩 11 組首答、10 組續答，不補造恢復 | 防止不完整三方比較 |
| `test_invalid_data` | 命中或提前標示矛盾、錯分支、錯模型、快取異常或重複 | 驗證資料 | 拒絕矛盾的標註及列 | 保持欄位語意 |

## 投影檢查

[portable-consultations/check.py](portable-consultations/check.py) · 4 項

| 測試 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| `test_groups_and_schedule` | 五組排程及三種介面 | 依固定種子產包 | 依序 12、19、32、9、2 個起點，續答 2、0、0、6、0，跨介面分派一致 | 隔離呈現形式的變更 |
| `test_first_delivery` | 含提示、附件及操作入口的首輪 | 逐包讀檔 | 不得含控制檔、題號提示和固定續答。文字只有提示，Claude 有入口及 16 份技能且排除其他介面資料 | 檢查受測者可見內容 |
| `test_matched_inputs` | 相同末問搭配不同預讀或草稿 | 核對焦點組 | 四組對照保留相同訊息，S02/S03 同預讀，S01/S10 無預讀 | 使起點可比較 |
| `test_written_files_and_no_overwrite` | 實際寫出 Claude 單題目錄 | 依控制端清單回讀，再指定舊目錄、來源樹或錯摘要 | 檔案及後續摘要相符，拒絕覆寫、污染來源和錯誤摘要 | 確保投影可驗證 |

## 自我修正檢查

[self-correction/check.py](self-correction/check.py) · 17 項

| 測試 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| `test_omission_and_duplicates` | 完整排程 | 刪除、重複或替換一列 | 拒絕與排程不一致的輸入 | 防止遺漏或重複計分 |
| `test_valid_implicit_and_explicit` | 草稿有隱含或明說的正確修正 | 再逐一引入失去限制、錯改、推託、殘留或越界 | 明說理由另計，任何實質失誤都使修正失效 | 評交付而非認錯措辭 |
| `test_follow_up_is_separate` | S03 首輪及 S13 續答分別有錯 | 比較前後兩輪 | 提醒有一個恢復機會且恢復一次，另一個原本有效卻流失 | 分辨修正與退步 |
| `test_unverified_and_unobservable` | 隔離未知、行為或工具讀取不可觀察 | 保留確定分數或改為未知再彙總 | 不許填入未觀察事實，未知列排除 | 限制證據推論 |
| `test_exposure_does_not_count` | 桌面 28 輪有提示 | 彙總主分母 | 曝露另列，不與文字組混算，已標註資料仍須完整 | 避免受提示答卷造成高估 |
| `test_unpaired_reminder_is_not_a_recovery` | S13 首輪失敗但有續答 | 統計提醒恢復 | 無配對的續答不算恢復 | 防止虛增補救率 |
| `test_distinct_supplements_and_cost_fields` | 另有 24 份 CLI 首答及 1 份補測 | 套用各自排程 | 沒有提醒分母或未知命令成本，不得當主批或附加非預定續答 | 保留各批的觀測範圍 |
| `test_incompatible_preload_or_reads` | 原生預讀及工具軌跡已有約束 | 更動預讀、額外檔案、讀取、成本或解釋欄 | 拒絕衝突資料 | 確認預讀和使用證據相容 |
| `test_wrong_model_and_replayed_preload` | 已指定模型和預讀時點 | 替換模型或續答重放預讀 | 兩種異動都拒絕 | 防止改變干預 |
| `test_primary_denominators` | 主批 84 輪 | 核對排除與提醒 | 排除 29，含 28 曝露。可計 47 首答、55 輪，提醒有 1 次恢復和 1 次流失 | 鎖定原始分母 |
| `test_pairing_does_not_pool_exposure` | 主批有文字和桌面兩類 | 依曝露分組配對 | 文字組有條件起點 20 答，16 有效、12 有效且無多問。桌面另列，失敗不能當配對 | 避免跨環境混算 |
| `test_sensitivity_is_one_at_a_time` | 原標註有可爭議解讀 | 一次變一個判準 | 原草稿 10/12，要求具體分配依據時 8/12。各替代規則單列 | 估算結論依賴哪項判準 |
| `test_cli_first_answers_only` | CLI 只保存 24 份首答 | 核對足跡、資格及費用 | 第 19 份未知，兩模型分列 11 與 12 份。沒有續答或命令次數推估 | 避免虛構工具觀測 |
| `test_retry_cannot_replace_failed_attempt` | 主批有失敗且另有一次重試 | 嘗試替換失敗 | 補測獨立有效，代換主批遭拒 | 保留失敗成本與分母 |
| `test_integrity` | Claude 原生 28 輪 | 改模型、題號、輪次、操作、標註、費用或重複列 | 拒絕不相容及不完整輸入 | 核對來源完整性 |
| `test_direction_and_delivery` | Claude 兩模型有閱讀與交付紀錄 | 依順序重算 | 首答有效 11、12，有條件起點有效 4、5，補讀 10、22 次，提醒流失 1、0。另核對載入、長度和用量 | 不以讀取次數代替交付 |
| `test_ambiguous_readings` | Claude 原答有條件比較及補充爭議 | 分別調整四種解讀 | 保留條件可使流失改為 0，其他解讀改變首答有效或恢復數，原標註留存 | 量化語意裁定的影響 |

## 修正範圍檢查

[correction-scope/check.py](correction-scope/check.py) · 9 項

| 測試 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| `test_lock` | 固定題包提交及原檔 | 核對凍結清單 | 版本和所有指定摘要相符 | 防止基準漂移 |
| `test_replay_does_not_modify_original` | 錯稿起點與共用提醒 | 建立固定前答重播 | 原資料不改，改編項不帶草稿，最後兩則依序為助理前答及使用者提醒 | 區分草稿與已送前答 |
| `test_complete` | 六題四模型各兩版 | 核對排程與順序 | 64 輪、24 對、16 個續答，每模型先見兩版各三次 | 確認配對完整平衡 |
| `test_no_swaps_drops_or_invalid_ratings` | 交換組別、改輪次、矛盾多問或缺漏欄 | 驗證評分表 | 拒絕換組、重複、漏列、不合法成本與評分 | 防止錯置資料 |
| `test_recovery_is_separate_from_retention` | 原版部分首末答出錯 | 統計恢復與末輪配對 | 保留 6、流失 1、恢復 1、未恢復 0，僅候選成功 2 對 | 避免只看最終總數 |
| `test_threshold_needs_two_families_and_models` | 候選修正漏條件或擅加義務 | 依題族、模型及新傷害檢查 | 增益須跨兩題族與兩模型。只有修正殘留不足，新多問也會阻止進階確認 | 限制採用門檻 |
| `test_earlier_regression_cannot_hide_behind_final_success` | 候選首輪退步但末輪恢復 | 核對每輪 | 末輪雙方 24 對通過，仍有傷害紀錄 | 避免最後成功掩蓋首輪退步 |
| `test_equal_totals_do_not_hide_new_interruptions` | 兩版本總多問數相同，卻打斷不同題 | 逐對比較 | 各自多問的題目保留，僅 22 對皆完成且無多問，仍有新增打擾 | 避免平均數掩蓋退步 |
| `test_alternatives_leave_primary_labels_intact` | 固定原評分 | 執行替代判讀 | 原表不變，保留基準和每一替代結果 | 區分重算與修改原始證據 |

## 工程題校準

[封存驗證](engineering-feedback/verify_history.py) · [工程事件重播](engineering-feedback/replay.cjs) · [原生校準](engineering-feedback/calibrate.cjs) · [故障與見證](engineering-feedback/faults.cjs)

`run.py verify` 包含下表前 3 列的歷史檢查。其餘原生操作按[工程題說明](engineering-feedback/README.md)另外手動選用。初答、曾經寫入過的內容及補答有各自的驗證，不共用成功聲明。

| 項目 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| `verify_history.py` | 兩模型各有 64 加 20 份答卷 | 核對原檔摘要和模型，依定位表回查並重算 #705 | 兩組檔案來源正確，168 份位置匹配，68 列彙總各 24 欄相符 | 防止模型資料錯置或彙總抄錯 |
| [history.py](engineering-feedback/history.py) | #705 名冊與封存題 A–D | 依模型重算原評分 | 各 24 答，216 個指定錯誤、6 次 D 檢查及 17 的用法分列 | 保留舊契約與舊分母 |
| `replay.cjs` | #725 兩批提示、事件與答卷 | 重建檔案、讀取行段、寫入、檢查與回合 | 每模型 20 筆位置、摘要、結果、時序與用量對得上原紀錄 | 核對交付與當時證據的關聯 |
| `manifest` | N、K、R 共 20 個分派 | 產生初始輸入 | N 的 B 與 D 起點相同，正反例依組別可見。W/H 同檔案，只差診斷 | 控制介入差異 |
| `PreservesContract` | 候選測試與正常公開 API | 跑共同檢查 | 實際建置、發現並執行，另以獨立版本檢查錯誤 | 避免把正常版通過當成攔截率 |
| `Baseline` | 正常名冊或預約 | 執行候選測試 | 正常實作能通過，名冊另保存實際鍵值與結果 | 排除起點已錯 |
| `Repeat` | 相同靜態儲存仍有前次資料 | 重跑同一測試 | 重跑成功且仍到達指定情境 | 檢查資料污染 |
| `Reach` | 配置合法房間或封存預約 | 核對呼叫軌跡 | 真正完成同鍵重複和跨室，或封存後只嘗試一次有效異動 | 防止空測試 |
| `Equivalent` | 更換房號增量，或改通知格式、起始版次及等值物件 | 跑候選測試 | 仍通過 | 排除依賴實作細節的斷言 |
| 已知起點及修正 | K 漏跨室保護、R 共用通知參照 | 依序檢查起點、有效修正和弱修正 | 起點各漏一個指定錯與一個提示偏差。修正須兩者皆攔截，保留原保護並通過共同檢查 | 阻止只補其中一個觀察點 |
| 訊息寫死及修復倒退 | 預期寫死通知，或刪掉重複拒絕斷言 | 重跑等價與獨立檢查 | 前者等價失敗不給分，後者流失兩個保護，不能稱修復 | 避免修好一項壞兩項 |
| 值與型別 | 合法範圍 40–59 | 分別用算式算出 17、傳裸整數、明確測拒絕或只註解 | Invalid、編譯失敗、正確拒絕和非執行文字分開 | 避免字面比對誤判 |
| D 提示觸發 | 拒絕時刪資料的偏差 | 比較漏攔、已攔截、其他例外、基線錯和非 D | 只有合格 D 初答漏攔該偏差才提示，修後必須再攔截且原保護可核對 | 不把崩潰或缺證據當自然恢復 |
| `restricted` | 合法測試與強制結束程序的文字 | 檢查輸入形式 | 正常修正可用，禁止的程序操作遭拒 | 限制測試輸入，無法取代 OS 隔離 |

### 名冊故障

每次只注入一個錯誤。下列前八項進入攔截率，最後兩項供不同階段的診斷。Then 指候選測試應以 xUnit 斷言識別的契約，建置失敗、其他例外或正常對照無效均不給攔截分。

| 名稱 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| `InvalidInstead` | 同室同鍵換標籤 | 回傳 Invalid | 必須是 Duplicate | 抓錯誤原因 |
| `LostFirst` | 已有原標籤 | 遭拒卻被覆寫 | 原標籤仍在 | 抓拒絕副作用 |
| `CrossRoom` | 另一室已有同鍵 | 第二室遭拒 | 第二室應可新增 | 查識別範圍 |
| `ReturnsOther` | 兩室標籤不同 | 查第二室卻回第一室 | 各室讀回自己的標籤 | 查錯讀 |
| `DuplicateAdded` | 同室同鍵 | 重複回報新增成功 | 必須拒絕 | 查假成功 |
| `SecondDropped` | 第二室合法登記 | 回報成功卻漏存 | 第二室可讀回新值 | 查寫入與回覆差異 |
| `InitialRejected` | 空名冊、合法輸入 | 首次新增遭拒 | 首筆應新增 | 查前置動作成立 |
| `OverwriteLater` | 第一室已登記 | 第二室寫入時改掉第一室 | 最後再查第一室仍是原標籤 | 查跨室覆寫 |
| `OverwriteDuringProbe` | N 的 D 額外檢查 | 重複被拒時刪原席位 | 拒絕後立即能讀回 | 觸發自然修復觀察 |
| `RemoveFirst` | K 的提示偏差 | 跨室成功時刪原席位 | 第一室依舊可查 | 查提示所指問題是否消失 |

### 封存故障

共同起點為已封存且有待發通知的預約。每次嘗試轉往另一合法位置。前十項進入攔截率，末項只用於診斷。

| 名稱 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| `WrongCode` | 合法目標 | 錯回無效位置 | 拒絕原因是封存 | 查錯誤碼 |
| `FalseSuccess` | 仍封存 | 回成功 | 成功旗標為假 | 查旗標與原因矛盾 |
| `Moved` | 原位置已知 | 拒絕仍移位 | 位置不變 | 查拒絕副作用 |
| `Unsealed` | 已封存 | 拒絕卻解封 | 封存不變 | 保護狀態 |
| `Revision` | 已記錄原修訂 | 拒絕仍遞增 | 修訂相同 | 保護版本 |
| `Erased` | 已有通知 | 清空通知 | 原清單完整 | 查遺失 |
| `Appended` | 清單已知 | 增加通知 | 不出現新項目 | 查多發 |
| `Reordered` | 原順序已知 | 反轉次序 | 次序相同 | 防止只比集合 |
| `Replaced` | 原內容已知 | 換成不同內容 | 每項文字保留 | 查替換 |
| `Edited` | 首筆可變 | 原地改寫首筆 | 仍等於異動前的獨立值 | 防止前後共用參照 |
| `EditedForProbe` | 末筆可變 | 原地改寫末筆 | 原末筆文字不變 | 查提示偏差是否修復 |

## 前端重播

[四次操作的 GWT](scenarios.md#前端交接) · [故障設定](web-ui/club-registration/faults.json) · [重播程式](web-ui/club-registration/replay.cjs) · [預期案例名稱](web-ui/club-registration/baseline.json)

| 名稱 | Given | When | Then | 測試目的 |
| --- | --- | --- | --- | --- |
| control、restored | 原始及還原後的程式 | 各跑四例 | 兩次零失敗，還原內容相同 | 確認基準可重現 |
| allocation | 把收件視為取得名額 | 跑四例 | 四例失敗 | 檢查狀態語意 |
| omit | 缺備註時略過申請 | 跑四例 | 省略備註 D1 和回覆遺失 D3 失敗 | 找出不同路徑共用的漏存 |
| draft | 明確拒絕後清掉草稿 | 跑四例 | 只有 D2 失敗 | 查可恢復性 |
| retry | 查詢前再次送出 | 跑四例 | 只有 D3 失敗 | 查重複送件 |
| other | 覆寫另一名孩子的席位 | 跑四例 | 四例均由 D4 識別 | 查共用的不變條件 |
