# SPRIBE Mines 機率介面 v1

平台 ID 118022005；遊戲 `mines`。一次下注可能經過多次開格才結束，請把同一個 JSON 的 `spinReq`、`data` 和所有 `steps` 一起使用。

## 檔案形狀

- `capture_round_id`：工具依 session 與順序生成的捕獲 ID。此批即時 gameplay 封包沒有伺服器局號，不把本機序號冒充原始單號。
- `mode`：`bet` 或 `autoPlay`，直接來自請求指令。
- `currency`：來源幣別 IDR。
- `complete`：是否收到踩雷／收款／autoPlay 結果的終局。新下注及中途開格也會即時輸出，但 complete=false 時不可當完整已結算回合。
- `spinReq`：原始下注輸入，不改欄位名字。
- `data`：原始 betResponse 或 autoPlayResponse 的完整應用層內容。
- `steps[]`：原始順序的 `openCell` 或 `cashOut`，每筆也有 `spinReq` 和 `data`。autoPlay 通常一步回傳整回合，steps 為空。

## 輸入欄位

| 欄位 | 語意與本次值 |
| --- | --- |
| `spinReq.bet` | 實際來源幣別金額，本次 4500 IDR；不套 FaChai moneyRatio |
| `spinReq.minesAmount` | 地雷顆數，本次 3 |
| `spinReq.clientSeed` | 原始客戶端 seed 字串；是遊戲輸入，不是登入憑證。未驗證完整公平性推導 |
| `spinReq.selectedCells[]` | autoPlay 原始選格，每筆 index／row／column；保留順序 |
| `steps[].spinReq.row/column` | 手動開格位置，均從 1 開始。棋盤 5×5 |
| `cashOut` 的 `spinReq` | 原始空 SFSObject，JSON 為 `{}` |

## 回應欄位

| 欄位 | 語意 |
| --- | --- |
| `code` | 200 為成功；失敗保留在 raw，不充成功樣本 |
| `balance` | 該回應時點的餘額，IDR |
| `winAmount` | 依訊息類型讀取。**betResponse 的 winAmount=4500 是起始數值，不能當已支付派彩** |
| `openCellResponse.win` | 該次是否開到安全格，不等於回合已獲利 |
| `cashout` | 當下可收取的金額，中途數值不是已入帳金額 |
| `nextTile` | 下一個安全格提示倍率；本版前端配合初始化 coefficients 表計算提示，不能當目前已結算倍率 |
| `openCell.rows/columns` | 已開格的原始座標；注意回應複數名稱與請求單數名稱不同 |
| `openCell.cellNumber` | 原始格號，1–25，本次對應 `(rows-1)*5+columns` |
| `endGame` | 踩雷終局或 autoPlay 的整回合結果，包含地雷位置、betAmount、winAmount、balance、multiplier 等 |
| `cashOutResponse` | 手動收款終局，終局欄位直接在 data，沒有多包一層 endGame |
| `mines[]` | 終局揭示的地雷座標／格號，非下注前就可知的地雷資料 |
| `multiplier/coefficientSum` | 終局顯示／回收係數；45 個終局 coefficientSum 均等於 multiplier。前端未直接讀 coefficientSum，完整跨模式定義未證明；不能累加逐格倍率或再乘一次派彩 |
| `isMaxWinAutoCashOut` | 原始布林值；本次沒有 true 案例 |

計算回合派彩只用終局的 winAmount，不把 betResponse 或每個安全格的 cashout 累加。金額保留來源值；不要用畫面／回應中截短的倍率再乘下注重算。例如本次收款 4960.22，而顯示 multiplier=1.10，直接相乘會不同。

## 回放與修改

```sh
python3 replay.py --rounds 20261116T102254+0800-0028
```

頁面左上角顯示下一個原始動作。0028：下注4500／地雷3 → 第5列第2欄 → 收款。mock 嚴格保留這條互動路徑；不支援任意開格位置套相同結果。未捕獲的輸入／模式會拒絕，且不消耗步驟或扣本機餘額。

math 預設在每局與每步送結果前重讀。可以修改數字，維持型別、欄位與陣列形狀；未知欄位原樣保留。若改可收款金額，也要同步修改終局 winAmount 及相關倍率／演出資料；adapter 不會替機率團隊自算結果或補造缺失結構。新增狀態須先擴充本款 schema 與驗證。

本機示範曾用臨時複本把 0028 的 openCell cashout 與 cashOut winAmount 從 4960.22 改為 5000，並調整示範倍率，前端顯示／入帳已驗證；原始 math 未修改。

mock 只調整模擬帳本所需的 balance；其他結果依 math 回傳。進場的使用者名稱與 SmartFox tk 使用 LOCALMOCK，不含真站 token。原始 gameplay frame／typed template 在 wire；含登入內容的私人 sessions 不交付。

## 完整性與證據

45 回合：39 手動、6 autoPlay；8 手動收款、31 手動踩雷。753 個 frame 全部通過 SFS 解碼、保留型別與鍵順序後完整 payload 重建；未修改時原始完整 frame bytes 往返相同。壓縮 frame 在已驗證 payload 相同時保留原始壓縮表示，修改後重新壓縮；不是只驗盤面。

原始數學值是 SFS double／整數／布林／物件，這份 JSON 不含密文。math_mines.proto 描述本批已觀察欄位，已編譯並用 Google protobuf 核對45筆；JSON adapter 仍保留 proto 未定義的未知欄位，不透過 proto 丟欄位後再聲稱無損。

沒有把這批樣本頻率當成正式 RTP 或完整機率模型。僅覆蓋 IDR、下注4500、3顆地雷；其他下注、地雷數、免費局、最高派彩、斷線恢復尚無證據。

## 逐欄用途補充

完整已出現欄位、型別、例值、用途與確認程度見 [FIELD_GUIDE.md](FIELD_GUIDE.md)。覆蓋清單與原始 math SHA256 見 `../analysis/field_audit.json`。本次僅補欄位說明，逐局 JSON、schema、adapter 與 mock 保持原樣；未新增線上局數。
