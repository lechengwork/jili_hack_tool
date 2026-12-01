# 金刚传奇 极限路线 — S-LK03 機率介面

原始入口 title 為 **Legacy Of Kong Maxways**，catalog 與 GAME_START 回應均為 `S-LK03`。平台 ID 尚未核對，保留 null。這款原生是 AES-CBC 包裝的 `command.JSON`，採數值 JSON 與 `schema.json`，不製造 JILI proto。

## 已有資料

由 2026-05-15 兩份原始 HAR 重新核對，2026-12-01 補完逐局與離線流程：**31 個成對成功動作**，27 個 `604 SPIN`、4 個 `606 BUY_FEATURE`。PTS 21 筆、THB 10 筆分開；每次登入的初始化、幣別與金鑰各自處理。兩個來源共 80 個 AES 加密應用層 frame 已解密再加密，和原 ciphertext bytes 相同。來源 HAR／金鑰留在原私人工作區，不進交付。

另有 `spins_raw.json` 的 300 個只有結果的舊樣本，缺少每次原始請求與 wire；未把它們冒充完整 math／回放樣本。本次沒有新增官網局數，也不推導機率。

`math/<tnum>.json` 對應 `wire/<tnum>.json`。外層 `round_id` 是頂層服務端交易號 tnum 的字串，不是 CMS ID，也不保證等於內部子局的 tnum。`capture_session` 標記來源，`currency` 取同一登入的 acct.currency。原始 token/sessionId 僅替換成 `LOCALMOCK`，請求其餘欄位、serialNo 與完整結果保留。原始應用層 lexical 表示保存在 wire；再次登入 mock 使用新本機 AES key/IV。

## 原始輸入與金額

- `command=604` 是一般 SPIN，`606` 是 BUY_FEATURE。這兩個數字由本款前端直接確認，不能套舊 server 的 `game_start+10` 推算法。
- `spinReq.tb` 是本次已選動作的本金，**直接使用來源幣值**。一般樣本為 2／4／80，購買為 100／200。`line=200704` 是 Ways 組態，不再乘入扣款。
- `dmn` 是前端原拼字 domination；`lba` 是 lineBetAmt；`crd` 是 credit。本批一般本金等於 `lba×crd`；購買請求 tb 已是完整費用，不再乘免費次數。
- `606` 的 `bfs`、`lvl` 是購買選項。已有 15 次×初始1倍、10次×初始5倍、5次×初始10倍的原始選擇。隨機選擇與其他組合尚無成對樣本。
- PTS 的來源顯示符號是 €，**不等於 EUR**。不能混用 PTS／THB 的錢包或加總樣本求機率。

## 結果、連消與免費局

- `data.syb` 是這個結果的 48 格符號陣列；`data.lnw` 在本款是有序連消結果，包含 `rs`、`sbw`、`tw`。沿用原名稱，不能把它當普通付費線清單。
- `lnw[].rs` 是該連消步盤面，`sbw[].wn` 是中獎明細金額，該層 `tw` 是彙總。**不要把明細、連消與母層 tw 重複加總**。
- 購買局在同一個 `606` 回應內包含整包 `srs[]` 免費局，每個都有自己的盤面、連消、單號及免費狀態。免費子局 ssb 為0；不能各扣一次本金。4個購買樣本的最後子局 fg.spi 均為0。
- 本批結算回收：一般局讀 `data.tw`；購買局讀 `data.tw + sum(data.srs[].tw)`。例如 PTS 購買局 `14175692202`，費用200、免費合計118.2；並非頂層 tw=0 就代表整包輸光。這是本批原始封包結構，不宣稱其他未捕獲模式也一樣。
- `rid` 是內部模式／回合關聯，不用它當檔名；`tnum` 是本層交易號。`rsr`、`tkr` 是原始字串，不轉成陣列。
- 同名 `syb` 在 `lps[]` 邏輯資料裡可以是**單一符號代碼**，不是48格盤面。各路徑用途見 [FIELD_GUIDE.md](FIELD_GUIDE.md)；`ibg`、`ste` 等未有直接別名的旗標保留待確認。

## 修改與重播

在倉庫根目錄：

```sh
python3 -m pip install -r providers/spadegaming/requirements.txt
python3 providers/spadegaming/replay.py
# http://127.0.0.1:9098/launch（預設中文、PTS）
python3 providers/spadegaming/replay.py --currency THB
python3 providers/spadegaming/replay.py --rounds 14175690650
python3 providers/spadegaming/replay.py --source wire
python3 providers/spadegaming/replay.py --math-dir providers/spadegaming/games/S-LK03/validation/modified_math
```

選定單號時，入口將原版 resume 下注組態設為該樣本的輸入。手動選其他注額，須符合已有成對樣本；其他組合明確拒絕。購買樣本 `14175693265`：一般基準下注4 → 購買費200 → 選5次／初始10倍。原版會自動演完五次，總贏0，模擬餘額10000→9800。

機率團隊修改結果即可；原始請求、幣別、command、單號、鍵名與必要型別保留。盤面變更時要同步處理連消盤面／中獎格／金額；購買局要保留免費局順序及狀態一致性。adapter 驗證不能代替遊戲邏輯一致性。mock 在每次新動作重讀 math，當次回應用完整快照，避免半包混資料。重送同 serialNo 不重複扣款。

已提供 `validation/modified_math/14175690650.json`：頂層 tw 96→192，兩個連消的 tw 與符號 wn 同步加倍；盤面、請求及原始31份 math 不變。原版前端已顯示192，模擬餘額10000−80+192=10112。

## adapter 與導入

`math_adapter.py` 的 `round_to_math`／`math_round_to_wire` 可完整來回 sanitized `command.JSON`，保留未知鍵、順序、空白及未修改數字詞法。實際 AES frame 由品牌根目錄 `sg_codec.py` 處理。本款未觀察到獨立應用層簽章；AES-CBC 不是簽章驗證，TLS 另層。

品牌根目錄的 `import_capture.py` 只離線讀取明確指定 HAR，不登入或自動下注。每個成對成功動作完整 decode／re-encrypt／roundtrip 後原子寫入；已被機率改動的 math 回報 conflicts，不覆蓋。

```sh
python3 providers/spadegaming/import_capture.py /absolute/path/to/S-LK03.har
cd providers/spadegaming
python3 -m unittest test_replay -v
```

## 驗證範圍

31筆成對 math／wire、同一份原始前端的欄位別名、兩個幣別與普通／購買輸入分池、重送、循環、修改熱載入、輸入拒絕及不覆蓋修改檔已驗證。原版前端已驗一般連消、修改派彩192與5次購買免費局結束。程式只綁127.0.0.1，不轉送上游、不補隨機結果。

素材依本款程式、原始 config、JSON meta、Spine atlas與字型引用整理，727個明確依賴已存在，並以實際本機HTTP檢查。舊 HAR 漏存的原始回應已還原；其餘只從原版指定公開主機補同路徑／版本原檔，保留實際SHA256。部分檔名是版本代碼，不能誤當內容SHA。尚未證明完整動態依賴圖與所有特殊演出；未逐一做所有語系的瀏覽器演出、Windows、mobile、正式平台、斷線恢復或其他下注模式驗收。
