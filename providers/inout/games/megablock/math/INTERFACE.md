# MegaBlock 機率介面

來源：INOUT 官網免費 Demo，`game_mode=megablock`，2026-11-16，USD。使用者明確授權 10 局，本次實際完成 10 局：EASY 4、MEDIUM 2、HARD 2、DAREDEVIL 2；5 筆 win、5 筆 lose。總下注 1.20、含本金總回收 0.81 USD，不能用此小樣本宣稱正式 RTP 或機率分布。資料全部留在本款目錄，不另建交付包。

沿用 JILI 的 `math/<原始單號>.json`、`spinReq` 輸入／`data` 結果、專款 adapter 與本機 mock 工作方式。MegaBlock 原生是 Socket.IO／JSON；schema 為 `schema.json`，不套 JILI protobuf／加密／金額單位。每筆成功開局與子步驟完成完整解碼、byte round-trip 後即時原子寫入，不必等 finish。初始化、歷史、餘額與首筆被拒絕的字串金額請求都不是成功局數。

## 一局與子步驟

| 欄位 | 說明 |
| --- | --- |
| round_id／server_round_id | 官網 `get-my-bets-history.id` 原始 UUID 字串，與檔名一致 |
| capture_round_id | 本機 session＋成功開局序號，非伺服器局號；歷史回來前暫用於即時輸出 |
| round_id_source | 記錄歷史關聯證據：createdAt 必須位於該局 play 發送到 ack 接收的時間窗，並核對金額、幣別與最終贏分；歧義直接拒絕 |
| currency | 本次 USD，不能與其他 session 幣別混算 |
| complete | `data.isFinished`；尚未結算的即時檔是 false，不能當完整局統計 |
| spinReq | 原始 play 輸入，凍結該局下注、幣別與難度 |
| substeps[] | 最終回應之前的全部成功交換，依原順序各保存 spinReq、data；含開局及中途 step |
| finishReq | 對應頂層 data 的最後請求，可能為 step（落敗）或 payout（收款）；尚未完成時是最新成功請求 |
| data | 最新／最終回應，**不在 substeps 內再複製一份**，避免改兩處產生矛盾 |
| fairness／history | 事後歷史補上的原始公平性與結算資訊，不是登入金鑰；歷史完整未知欄位另保留在私有 session 原包 |

重建交換順序為 `substeps[]`，再接 `{spinReq: finishReq, data: data}`。原始遊戲 ACK 未帶單號；歷史取得後才遷移成 UUID 檔名。只有內容仍等於上次原始輸出的暫存檔可被遷移；機率已修改的檔案保留並報衝突。

## 已確認的原始請求

- `play.payload.amount`：JSON **數字**，本次 0.12 USD。字串 `"0.12"` 的首筆探索請求被拒絕，未開局，沒有算進 10 局。
- `play.payload.currency`：`"USD"`。
- `play.payload.value.difficulty`：EASY／MEDIUM／HARD／DAREDEVIL，四種均有實包。
- 原版前端還會明確傳 `payload.gameType="megablock"`；直接擷取由已驗證的登入 gameMode 選款而省略。mock 只容許這個精確識別值作等價對應，其他 gameType、難度、金額或額外選項仍拒絕。
- `step.payload.lineNumber`：本次從 0 起依序 0、1、2。不得重排、漏步或把每一步算成新局。
- `payout`：本次無 payload，只有仍在 in-game 時才收款。落敗後不能再派一次彩。

## 已確認的原始結果

| 欄位 | 說明 |
| --- | --- |
| status | in-game／win／lose；不識別的狀態保留 raw 並報錯，不能冒充成功 |
| bet.amount／bet.currency／bet.decimalPlaces | 原始回傳字串金額、USD、2 位小數；本次 amount 均為 `"0.12"` |
| isFinished | 本次結算真值；不是每個 step 都結算 |
| coeff | JSON 數字，開局 0，成功 step 依難度增加；win 回應是收款倍數，lose 為 0 |
| winAmount | 原始字串，表示可收款／最終總回收，包含本金；**不另外加一次本金** |
| isWin | 本次終局才有，win 為 true、lose 為 false；缺省保留，不自行補值 |
| difficulty／lineNumber | 原始難度及當前步數欄位；開局尚無 lineNumber |
| collisionPositions | 終局危險／碰撞位置索引陣列；本款 10 局中，落敗時最小值等於當前 lineNumber，收款時大於當前位置。這是樣本用途判讀，非完整渲染或生成演算法驗證。保留完整陣列與超出路徑的值，不截斷。 |

已觀察 0.12 × 1.09 回傳 `"0.13"`、0.12 × 2.74 回傳 `"0.32"`；不要用二進位浮點重新推導或覆蓋伺服器原值。mock 派彩以 math.data.winAmount 為準，使用 Decimal 管理模擬餘額：開局扣 amount，最後一次完成時加 winAmount，中途 step 不入帳。

## 修改與回放

從 INOUT 根目錄執行：

```sh
python3 replay.py
# http://127.0.0.1:9096/game?gameMode=megablock&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en
python3 replay.py --source wire
python3 replay.py --rounds 476557c1-12c9-4329-944e-15e7f8286cb2
python3 replay.py --math-dir /absolute/path/to/math
```

畫面預設 USD 0.12／EASY。按 Play 會開局並執行第一個 step；依左上角「下一步」操作：下一步 payout 就按 CASHOUT，下一步 step 才再按 Play。樣本會依難度分池循環；未捕獲的請求組合拒絕，不能借別模式回應。每次新開局重讀 math，已驗證同一 server 不重啟也能套用下一局變更。進行中的局固定使用當局快照，避免半局改檔混狀態。

修改最終派彩用 `data.winAmount`；修改中途可收款值用對應 `substeps[i].data.winAmount`。若要一致的倍率與派彩，連同該階段 coeff 一起改。範例副本在 `../validation/modified_math/476557c1-12c9-4329-944e-15e7f8286cb2.json`：第一個成功 step 與最終 payout 的 coeff 改為 3.33、winAmount 改為 `"0.39"`。原版前端 CASHOUT／LAST WIN 已顯示 0.39，模擬餘額為 1000 − 0.12 + 0.39 = 1000.27。場景左側與下一層倍率標籤來自原始 config.coefficients，沒有假稱這些標籤會隨單局 coeff 改動。

不要改原始單號、幣別、下注與請求順序，不要刪未知欄位或改型別。若修改結果，原 fairness/history 是原始樣本證據，不能宣稱修改後結果仍通過原站公平性驗證。

## 雙向 adapter 與安全寫入

`../math_adapter.py`：`round_to_math(exchanges, round_id)` 回傳 math＋工程 wire template；`math_round_to_wire(math, wire)` 還原全部應用層 JSON。完整請求、完整 ACK array、未知欄位、字串／數字型別、小數表示、空白及鍵序均保留。重複 JSON key、未知簽章欄位、新狀態、缺欄位與不符幣別會保留原包並報錯，不能假成功。

32 筆遊戲交換的請求／回應完整 byte 相等，另由原生 JavaScript JSON.parse 解碼 64 個 payload。Socket.IO ack ID 在 mock 依本機連線重新生成；它不是機率參數。登入／心跳／傳輸層 frame 完整原包留 sessions，不把登入 token 放 wire 或 math。

`../live_export.py` 原子寫檔並保存私有 session/math_original；目標內容一旦與上次原始輸出不同，即報 conflict，保留機率修改。`../finish_capture.py` 只重驗、補轉與彙整，不是首次輸出必要步驟。此輪初次協定探索的首局，先確認 schema 再匯出；其餘九局逐個成功 ACK 即時輸出。

## 公平性與驗證範圍

已觀察的遊戲 ACK 是 TLS 上的明文 JSON，沒有獨立應用層簽章／加密欄位。10 局歷史的 `SHA512(serverSeed)` 均等於 hashedServerSeed；這是事後 hash 一致性檢查。尚未證明 combinedHash／decimal 到結果的演算法，也未觀察開局前承諾，不把它當完整 provably-fair 驗證。

已驗證 math/wire 的全 10 局後端回放、循環、同 server 熱載入、修改派彩、保護已修改 JSON，以及原版前端 EASY 的落塊、收款與修改 math 演出。尚未驗證其他下注、其他落塊路徑、bonus／免費局／促銷、autoplay、局中斷線恢復、Windows 實機、CMS 平台 ID 或真金平台。官網 manifest 的 hasBonusGame=false 只作來源設定，不代表所有版本都無 bonus。

mock 只綁 127.0.0.1，API／WebSocket／語系／素材均在本機，沒有上游轉送；CSP 阻止外部連線，畫面標示本機回放與模擬餘額。原版 Unity 顯示的 Online 數字不代表本機真的連線玩家。

公平性欄位補充：`decimal` 與 `String(Number(BigInt("0x" + combinedHash)))` 在三款共 30 局全部相符，是完整 hash 整數的 JavaScript Number 近似十進位表示；不是金額或倍率，且會損失精度。此檢查不等於證明 combinedHash 到結果的演算法。

## 逐欄用途補充

完整已出現欄位、型別、例值、用途與確認程度見 [FIELD_GUIDE.md](FIELD_GUIDE.md)。覆蓋清單與原始 math SHA256 見 `../analysis/field_audit.json`。本次僅補欄位說明，逐局 JSON、schema、adapter 與 mock 保持原樣；未新增線上局數。
