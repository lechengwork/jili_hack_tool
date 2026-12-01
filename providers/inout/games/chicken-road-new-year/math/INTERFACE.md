# Chicken Road Ice 機率介面

來源：INOUT 官網免費 Demo，原始 gameMode `chicken-road-new-year`，2026-11-16。使用者明確授權並完成 10 局，USD 0.12；EASY 4、MEDIUM 2、HARD 2、DAREDEVIL 2。本次 win 8／lose 2，總下注 1.20、含本金總回收 1.19 USD；不能以 10 局推導正式機率、RTP 或出獎規律。

沿用 JILI 的逐局 `math/<原始單號>.json`、spinReq 輸入／data 結果、雙向 adapter、即時原子寫入與離線 mock。內容依本款舊版前端與實包，不套 MegaBlock／JILI schema。協定原生為 Socket.IO JSON，必要 schema 為本目錄 schema.json；不是 protobuf。

## 逐局 JSON

| 欄位 | 說明 |
| --- | --- |
| round_id／server_round_id | 官網 gameService-get-my-bets-history 的原始 UUID 字串，與檔名一致；不是 CMS 平台 ID |
| capture_round_id | 本機 session＋成功 bet 序號；歷史回來前可作即時檔名，非原站局號 |
| round_id_source | 歷史 createdAt 必須在該局 bet 發送與 ack 接收時間窗內，且下注、幣別與終局贏分相符；歧義拒絕 |
| currency／complete | 本次 USD；complete=data.isFinished。未結算的即時檔不能當完整樣本 |
| spinReq | 該局原始 bet 輸入 |
| substeps[] | 最後回應之前的完整交換序列，各有 spinReq/data，包含 bet 與中途 step |
| finishReq／data | 最後請求及其結果。終局可能是 step 落敗，或 withdraw 收款；data 不在 substeps 重複一份 |
| fairness／history | 事後歷史補上的原始公平性與結算資訊，不是登入金鑰 |

重建順序為 substeps，再接 `{spinReq:finishReq,data:data}`。局號遷移與後續匯出都檢查上次原始輸出；機率修改過的檔案保留並報 conflict，不直接覆蓋。

## 本款原始輸入

- `bet.payload.betAmount` 是 **JSON 字串**，本次 `"0.120000000"`；USD 幣值，並非乘 100 的整數。前端轉換後 toFixed(9) 的表示不能冒當另一款金額單位。
- `bet.payload.currency="USD"`、difficulty 為 EASY／MEDIUM／HARD／DAREDEVIL；畫面的 Hardcore 對應原碼 DAREDEVIL。
- `step.payload.lineNumber` 從 0 起，本次涵蓋 0／1／2。順序完整保存，不能把每一步算成新局。
- `withdraw` 本次無 payload；落敗後不再收款。
- 原版前端在本機 auth 無地理標頭時附 `countryCode:null`，直接擷取省略此欄。mock 僅將缺省／null 視為等價的傳輸 metadata；其他 countryCode、bonusId、tournamentId、rng 等未捕獲組合仍拒絕。下注、幣別、難度與步驟不能改寫或借別模式回應。

## 本款原始結果

| 欄位 | 說明 |
| --- | --- |
| isFinished／isWin | isFinished 決定終局；本次終局才有 isWin。缺省不自行補上 |
| coeff | **字串**倍率；開局 `"0.00"`，成功步驟是目前可收款倍數，落敗 `"0.00"`。不改成 MegaBlock 的數字型別 |
| winAmount | 原始字串可收款／終局總回收，包含本金；不再加一次本金 |
| betAmount／currency | 回傳扁平欄位，本次 `"0.12"`／USD；不是 MegaBlock 的 bet 物件 |
| difficulty／lineNumber | 原始難度與步數；開局尚無 lineNumber |
| collisionPositions | 終局危險／碰撞位置索引陣列；本款 10 局中，落敗時最小值等於當前 lineNumber，收款時大於當前位置。這是樣本用途判讀，非完整渲染或生成演算法驗證。保留完整陣列與超出路徑的值，不截斷。 |

本款回應 **沒有 status 欄位**。初始化 get-game-state 的字串 `"null"`、心跳、餘額、歷史與設定不能充作成功遊戲結果。所有未知遊戲欄位都在 JSON 與 wire template 保留。

mock 使用 Decimal 管理本地錢包：bet 扣 betAmount，最後 isFinished=true 時只加一次 winAmount，中途 step 不入帳。winAmount 是權威樣本值，不用浮點乘 coeff 後擅自覆蓋。

## 修改與離線演出

在 INOUT 根目錄：

```sh
python3 replay.py --game chicken-road-new-year
# http://127.0.0.1:9121/game?gameMode=chicken-road-new-year&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en
python3 replay.py --game chicken-road-new-year --source wire
python3 replay.py --game chicken-road-new-year --rounds aba3b731-9fdb-4821-95f2-80443c97cba6
python3 replay.py --game chicken-road-new-year --math-dir games/chicken-road-new-year/validation/modified_math
```

按 0.12 預設注額，選 Easy，再按 Play；原版會 bet 並執行第一個 step。左上角下一步 withdraw 時按 CASH OUT；下一步 step 時才按 GO。各難度按樣本分池循環，未捕獲的路徑拒絕。每次新 bet 重讀 math，當局固定使用快照，避免半局混資料；同一 server 不重啟的熱載入已驗證。

獨立驗證副本 `aba3b731-9fdb-4821-95f2-80443c97cba6.json` 在 ../validation/modified_math/：第一個 step 與最後 withdraw 的 coeff 改為 `"3.33"`、winAmount 改為 `"0.39"`。兩處保持一致，原始 10 局不變。原版前端 CASH OUT 與 WIN 顯示 0.39，餘額 1000−0.12+0.39=1000.27；Chicken Road 的 WIN 卡另已顯示 x3.33。路上倍率標記仍來自本款原始設定表，不宣稱會隨單局 coeff 改變。

不要改單號、幣別、下注、難度、請求順序或刪除未知欄位；adapter 會拒絕改寫捕獲的 request 以及結果中的 betAmount／currency／difficulty。修改結果後，原 fairness/history 只作原始證據，不能宣稱修改後仍符合原站公平性。

## 完整雙向與即時寫入

../math_adapter.py 的 round_to_math／math_round_to_wire 依本款欄位處理；共用 lossless_json.py 只處理 JSON 詞法，不含遊戲 schema。完整 request JSON、ACK array、未知欄位、型別、鍵序、空白、字串跳脫與數字原始表示皆保留。37 筆遊戲交換的請求與回應完整 byte 相同，另由 JavaScript JSON.parse 解碼 74 個 payload。Socket.IO ack ID 在本機連線重新產生，非機率欄位。

../live_export.py 每筆成功 ACK 解碼／驗證後即時原子寫入 math，私有 session 保存 math_original／wire_original。首局探索先確認 schema 才匯出；後九局逐筆即時輸出。../finish_capture.py 只補轉、重驗與彙整，不是首次輸出的必要步驟。錯誤／未知簽章欄位／無法解碼與 round-trip 失敗均保留原包、明確報錯，不能產出假成功。

sessions 保存每次登入獨立金鑰、完整握手與有序原始 frames。登入 token／session 資料不進 math、wire、replay_data 或版本控制。

## 驗證與限制

- 原始單號、下注／幣別／贏分與時間窗均核對；10 局歷史 SHA512(serverSeed) 均等於 hashedServerSeed。這是事後 hash 一致性，不是完整 combinedHash→結果演算法或開局前承諾驗證。已觀察遊戲 ACK 無獨立應用層簽章／密文；TLS 是另一層。
- 全 10 局 math／wire 後端回放、循環、熱載入、修改派彩與保護已修改 JSON 通過。原版前端 Easy 的原始 math、wire、過路、收款與修改 math 演出通過；證據在 browser_validation.json 與 ../validation/*.jpg。
- 尚未驗證其他下注、其他落步路徑、其他外觀、bonus／免費注／促銷／autoplay、局中斷線恢復、Windows 實機與正式平台。CMS platform_id 仍未知，不用官網 UUID 代替。
- mock 只綁 127.0.0.1，API／WebSocket／素材／語系全本機，無上游轉送；第三方統計停用，本機 Online 為 0。頁面有模擬餘額標示，不發布外部網站。

公平性欄位補充：`decimal` 與 `String(Number(BigInt("0x" + combinedHash)))` 在三款共 30 局全部相符，是完整 hash 整數的 JavaScript Number 近似十進位表示；不是金額或倍率，且會損失精度。此檢查不等於證明 combinedHash 到結果的演算法。

## 逐欄用途補充

完整已出現欄位、型別、例值、用途與確認程度見 [FIELD_GUIDE.md](FIELD_GUIDE.md)。覆蓋清單與原始 math SHA256 見 `../analysis/field_audit.json`。本次僅補欄位說明，逐局 JSON、schema、adapter 與 mock 保持原樣；未新增線上局數。
