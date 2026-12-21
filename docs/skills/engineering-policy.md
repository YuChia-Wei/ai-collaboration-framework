# engineering-policy 使用說明

[英文原文](../../src/skills/engineering-policy/SKILL.md) · [繁中譯本](translations/engineering-policy.md)

[Skill 目錄](README.md) · [安裝與復原](../installation.md) · [完整命令契約](../../src/skills/engineering-policy/references/operations.md)

來源版本 `engineering-policy@0.1.2`。團隊可獨立選用 Git 訊息、提交檔案與工具能力檢查。只需 Python 3.11 以上的 3.x 與 Git，不依賴來源庫、IDE、網路或選配知識。版本與可信度以實際取得的 catalog、安裝 lock 及受管檔案核對為準。

## 安裝、採用與拒用

1. 用含此 skill 的 catalog 建立選配，在 selection 的 `skills` 加入 `engineering-policy`，保留原有選擇、bindings、adapters、專案輸入釘選與自訂內容。依安裝指南產生 subset，檢閱 plan、套用並 inspect。若目錄沒有此項，不能以同名本機工具冒充。這一步只安裝檔案。
2. 在專案根目錄執行以下命令，檢視隨附預設與摘要。團隊既有政策持續有效。先比較衝突，再決定作用範圍。未選用者可繼續用原檢查器。

```powershell
$Tool = '.ai/core/skills/engineering-policy/tools/policy.py'
$Policy = '.ai/project/engineering-policy.json'
$Offer = python -I -B $Tool inspect | ConvertFrom-Json
$Offer.defaults
$Offer.pin
```

3. 採用時，在團隊審閱的檔案放入以下結構。用 `$Offer.pin` 的實值取代範例，既有專案填入採用前最後一筆 `git rev-parse HEAD` 的完整值。全新專案沒有歷史時省略 `legacy_history_tip`。明確拒用則只保存 `{"decision":"declined"}`。工具不改寫任何檔案，也不把拒用當成驗證通過。

```json
{
  "decision": "adopted",
  "pin": {"version":"0.1.2","sha256":"<本次預設檔的 SHA-256>"},
  "legacy_history_tip": "<採用前的完整提交 ID>",
  "overrides": {
    "body": "always",
    "capabilities": {
      "rename": {"mode":"preferred","providers":[{"id":"ide","version":"1"},{"id":"sdk","version":"2"}]},
      "publish": {"mode":"disabled","providers":[]}
    }
  }
}
```

4. 將政策位置、適用條件、實際檢查命令寫進專案入口。只覆寫列出的欄位。預設的 `workflow` 模式允許小型直接工作只寫標題。需要每筆都有 Why、What、Validation 才選 `always`。CI 應從可信基準取得工具與政策，避免讓待驗變更選自己的驗證器。

## 提交與驗證

```powershell
python -I -B $Tool inspect --policy $Policy
python -I -B $Tool check --policy $Policy --message-file message.txt --issues '#12,#34' --workflow task-1 --ai
python -I -B $Tool check --policy $Policy --commit HEAD
python -I -B $Tool check --policy $Policy --range "$Base..$Head"
```

每筆對應一個可審閱行為。工作項目用 `feat(#12,#34): ...`，無工作項目用 `fix(parser): ...`。先驗證完整訊息檔，再用同一份檔案提交。實際 Issue、工作紀錄、評估 ID 及貢獻者須逐筆另核對。CI 取完整歷史，使用已核實的起訖點。讀取 JSON 每筆的 status、errors 與 limits。範圍內較晚的修補不會消除先前缺檔。只檢查可靜態判斷的直接引用，動態腳本與條件式專案仍要另查。重要里程碑用乾淨工作樹還原、建置或執行相關測試，頂端再做整合驗證。

## 不同主機

團隊只放操作、要求等級及相容的提供者契約。個人以 `--prefer` 在允許項中排序，CI 用 `--ci` 忽略偏好。每次切換主機、SDK、工作樹、版本或未提交內容後，重新確認工具回報的專案根、solution、操作、版本、索引涵蓋及權限。依[輸入格式](../../src/skills/engineering-policy/references/operations.md)產生當次觀察檔，放在版本控制外。只有這份短期檔案需要主機路徑。命令比對呼叫端提供的證據，不連線探測 IDE。

```powershell
python -I -B $Tool resolve --policy $Policy --operation rename --solution App.slnx --run $RunId --observations $Probe --prefer sdk
```

必要能力缺失時，只停受影響的操作。優先項缺失可在政策允許下改走其他路徑並說明限制。選配可省略，禁用不可呼叫。沒有可用模型時先做確定性檢查，保留需要推理或獨立審查的缺口。一般模型搭配單代理即可開始，不預設外部服務或高階額度。

## 升級與復原

舊版不會自動取得新選配。受支援的 managed 安裝依[升級程序](../installation.md)先比對新舊 selection、lock、預設與覆寫，保留團隊檔及拒用。預設摘要或版本不符時 inspect 會列出衝突，檢查暫停。取得團隊決定後才調整 pin，不能移動歷史界線來消除失敗。機器偏好和當次觀察不可遷入共用設定。套用失敗時保留原始請求、journal 與 recovery 目錄，依該版引擎 inspect／recover，再核對 lock 和專案檔。若已成功套用但不採新版，依支援的維護程序回到相符套件與原決策，避免手改受管內容。
