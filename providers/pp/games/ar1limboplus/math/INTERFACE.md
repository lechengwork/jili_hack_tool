# Limbo+ 機率介面

平台 ID `129092943`；PP code `ar1limboplus`。來源為使用者於 2026-11-16 手動產生的 IDR 樣本：10 筆 doBet（5 中獎／5 未中獎），以及 5 筆 doCollect。完整 17 筆遊戲交換（含 2 筆初始化）的請求和回應皆通過 byte round-trip。

每個 `<rid>.json` 是一筆投注結果，保留 PP 原始欄位名稱。`spinReq` 是輸入、`data` 是結果；有獨立入帳時附 `settlement`。給機率的 JSON 沒有 mgckey、session key 或密文。`rid`／`round_id` 用字串，避免跨語言數字精度問題。金額已轉為數字，原始小數位、千分位、鍵順序及未知欄位保留於工程 `wire/` template，由 adapter 無損還原。

## 已確認的輸入

| 欄位 | 說明 | 本次樣本 |
| --- | --- | --- |
| `currency` | 來源幣別，金額以此為單位 | IDR |
| `spinReq.action` | PP 原始動作 | doBet |
| `spinReq.symbol` | 遊戲代碼 | ar1limboplus |
| `spinReq.c` | 投注金額；此款本次 l=1，實扣 2,000 IDR | 2000 |
| `spinReq.l` | 客戶端送出的原始欄位 | 1 |
| `spinReq.inp` | 目標倍率乘 100；2.00x 送 200 | 200 |
| `spinReq.index/counter/repeat` | 通訊序號／重送欄位，非機率參數 | 保留來源值 |

`inp` 語意依原始 `Limbo_BetManager.SendBetRequest` 與實包核對：`Math.round(targetMultiplier * 100)`。客戶端允許倍率範圍 1.05–10000，故 inp 為 105–1000000；目前只抓過 inp=200，其他值沒有真站樣本。`c*l` 為本機 mock 使用的下注計算；因實包 l 全部為 1，不宣稱驗證過其他 l。

## 已確認的結果與入帳

| 欄位 | 說明 |
| --- | --- |
| `data.rid` | 原始局號，與檔名／round_id 一致 |
| `data.trail.rm` | 伺服器結果倍率；原本 trail 中 `rm~值`，客戶端直接用於演出 |
| `data.trail.tr_rtp` | 原始 `tr_rtp` 數值；本次 97.50，不是樣本算出的 RTP |
| `data.tw` | 本筆總贏分；本次 0 或 4,000 IDR |
| `data.w` | 原始 w 贏分欄位，本次等於 tw；不假定所有款或模式都如此 |
| `data.na` | 下一動作；bt 可再投注，c 需 doCollect |
| `data.balance/balance_cash/balance_bonus` | 此回應當下的餘額。本次中獎 doBet 尚未把派彩入帳 |
| `settlement.data.balance` | doCollect 後的餘額，中獎派彩於此入帳 |
| `data.c/l` | 伺服器回傳的原始下注欄位 |
| `data.ntp` | Net Position：工作階段累計淨輸贏顯示值；下注扣本金、collect 加回收，可為負。前端 NetPositionFOX 直接讀取，不是本局派彩 |
| `data.stime` | 伺服器時間戳（毫秒） |
| `data.index/counter/sver` | 通訊序號與服務版本，非盤面機率 |
| `data.dp_mu/dp_w/dp_c` | 本次中獎回應才出現：2／4000／1。dp_mu 與目標倍率相符、dp_w 與 tw/w 相符，屬樣本對照；dp_c 仍無法區分旗標或計數。完整定義未確認，原樣保留 |

不要把 `data.tw` 與 `settlement` 入帳再加一次當成兩筆派彩。10 筆樣本只有一種下注與目標倍率，不可用 5/10 中獎比例宣稱正式機率或 RTP。未抓其他下注、倍率、促銷局、限制派彩或斷線恢復等模式。

## 修改與回放

```sh
python3 replay.py
python3 replay.py --rounds 929777464000
python3 replay.py --source wire
python3 replay.py --math-dir /absolute/path/to/math
```

預設從 `math/` 每次投注前重讀。選擇樣本對應的下注 2000、目標 2.00x。未捕獲的完整 action/c/l/inp 組合會拒絕，不會套另一模式。

已驗證把 `929777464000.json` 的 `data.trail.rm` 從 4.44 改成 3.33，可在不重啟 server 的下一次回放讀到；`tw` 仍為 4000。若要改派彩，`tw`、`w`、相關 dp 欄位與對應演出需保持合理一致；adapter 不會替機率改算結果。不要刪欄位、改資料型別或憑空加入封包欄位。未知欄位在 JSON 中維持中性原名與原值。

mock 只把必要的 `index/counter/stime` 與模擬餘額改為當前本機工作階段值；派彩以 math.tw 為準，na=c 時在 collect 後入帳。它是捕獲樣本回放器，不是機率結果產生器。回放頁有「本機回放・模擬餘額」標示，沒有上游網路請求；原始前端的場景驗證使用獨立 LOCALMOCK_CONTEXT，不含真站登入資料。

## 工程驗證

`math_adapter.py` 支援完整 PP key=value payload 的雙向轉換；保留原本缺省、鍵順序、數字表示、trail 項順序及未知欄位。未修改時完整請求與完整回應 bytes 相同；簽署／加密協定不適用本款已觀察的 gameService 明文字串，前端載入場景的簽署 context 是另一層。

即時擷取成功結果會立即驗證後原子寫入 math，doCollect 到達後補 settlement。機率已修改的檔案不會覆蓋，原始資料留在私人 session/math_original 並回報衝突。解碼、缺欄位或 round-trip 失敗會保留 raw 與明確錯誤。第一次協定探索階段的 10 筆先完成 schema 才匯出；現行 capture.py 已內建即時匯出，無須等 finish。

`math_ar1limboplus.proto` 描述本次已觀察的數值介面，JSON adapter 仍會保留未定義欄位。新增樣本出現新欄位時須擴充 proto／文件，不能讓 proto 丟棄未知內容後宣稱完整 round-trip。

## 逐欄用途補充

完整已出現欄位、型別、例值、用途與確認程度見 [FIELD_GUIDE.md](FIELD_GUIDE.md)。覆蓋清單與原始 math SHA256 見 `../analysis/field_audit.json`。本次僅補欄位說明，逐局 JSON、schema、adapter 與 mock 保持原樣；未新增線上局數。
