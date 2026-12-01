# SPRIBE Mines 欄位速查

這份表解釋已抓到的 gameplay math，包含工具外層、原始輸入、結果與子步驟。用途是看懂資料及維護 adapter/mock；不推導機率，也不把「列出所有欄位」說成所有規則都已驗證。

目前 45 回合、80 個欄位路徑，全部列出。已確認＝實包／前端或工具實作有直接依據；可判讀＝用途明確但完整跨模式定義未驗證；待確認細節＝仍不能唯一命名，原樣保留。

同名欄位在不同訊息階段可能不同，請看完整路徑。`[]` 是陣列元素，不是另一個封包鍵；表中 integer/number 是現有 JSON 觀察型別，原始 SFS／form 詞法另由 wire 保存。

| 欄位路徑 | 型別／例值 | 出現回合 | 大概用途 | 依據程度 |
| --- | --- | --- | --- | --- |
| `schema_version` | integer；1 | 45/45 | 本機 math 介面格式版本；不是遊戲服務端版本。 | 已確認 |
| `capture_round_id` | string；識別／種子文字（例值省略） | 45/45 | 本機 session＋成功開局序號，不是伺服器原始單號。 | 已確認 |
| `currency` | string；"IDR" | 45/45 | 本檔來源幣別；所有金額以該幣別解讀，不能混幣別加總。 | 已確認 |
| `complete` | boolean；true | 45/45 | 工具判定本回合已有終局；false 代表仍在進行，不是錯誤或輸掉。 | 已確認 |
| `mode` | string；"autoPlay"、"bet" | 45/45 | 原始下注指令：bet 為手動開格流程，autoPlay 為預選格整回合。 | 已確認 |
| `spinReq` | object；{}／[] | 45/45 | 原始輸入物件；欄位依這個動作解讀。 | 已確認 |
| `spinReq.clientSeed` | string；識別／種子文字（例值省略） | 45/45 | 客戶端公平性種子字串，下注輸入之一；不是 SmartFox 登入 tk。 | 已確認 |
| `spinReq.bet` | number；4500.0 | 45/45 | 下注本金，來源 IDR，本批 4500。 | 已確認 |
| `spinReq.minesAmount` | number；3.0 | 45/45 | 本回合地雷數，本批 3；邏輯上是整數，原 SFS 輸入型別仍照 wire 保留。 | 已確認 |
| `data` | object；{}／[] | 45/45 | 該訊息的原始應用層結果；逐欄位說明見子路徑。 | 已確認 |
| `data.code` | integer；200 | 45/45 | 應用層回應碼，200 為成功；非 200 不能充作成功樣本。 | 已確認 |
| `data.winAmount` | number；4500.0 | 39/45 | 手動 betResponse 的起始金額，本批 4500，不是已支付贏分；autoPlay 結算要讀 endGame.winAmount。 | 已確認 |
| `data.balance` | number；3088380.0、3092880.0、3097380.0 | 39/45 | 該回應當下的來源 IDR 餘額；mock 只替換本機帳本餘額。 | 已確認 |
| `data.multiplier` | number；1.0 | 39/45 | 該訊息階段的顯示／回收倍數；起始為 1，終局為結算倍數。展示有截短，不用它重算精確 winAmount。 | 已確認 |
| `data.nextTile` | number；1.1 | 39/45 | 下一個安全格的提示倍率，不是目前已結算倍率。此版本初始化有 coefficients 表，前端用下一倍率算提示。 | 已確認 |
| `data.currency` | string；"IDR" | 39/45 | 此訊息的金額幣別，本批 IDR；不是幣別倍率。 | 已確認 |
| `data.win` | boolean；false | 39/45 | betResponse 的初始 win=false 旗標，不能據此說回合已輸；autoPlay 的真結果要看 endGame.win。 | 已確認 |
| `data.cashout` | number；4500.0 | 39/45 | 目前可領的總回收，含本金；安全格逐步更新但尚未入帳，踩雷可變 0。 | 已確認 |
| `steps` | array；{}／[] | 45/45 | Mines 的有序開格／收款步驟，與同檔下注屬於同一回合。 | 已確認 |
| `steps[]` | object；{}／[] | 39/45 | Mines 的有序開格／收款步驟，與同檔下注屬於同一回合。 | 已確認 |
| `steps[].command` | string；"cashOut"、"openCell" | 39/45 | 局內步驟指令 openCell 或 cashOut，不是新一局。 | 已確認 |
| `steps[].spinReq` | object；{}／[] | 39/45 | 原始輸入物件；欄位依這個動作解讀。 | 已確認 |
| `steps[].spinReq.row` | number；1.0、2.0、3.0 | 39/45 | 手動／autoPlay 輸入的列，1..5；不是 0 起座標。 | 已確認 |
| `steps[].spinReq.column` | number；1.0、2.0、3.0 | 39/45 | 手動／autoPlay 輸入的欄，1..5；不是 0 起座標。 | 已確認 |
| `steps[].data` | object；{}／[] | 39/45 | 該訊息的原始應用層結果；逐欄位說明見子路徑。 | 已確認 |
| `steps[].data.code` | integer；200 | 39/45 | 應用層回應碼，200 為成功；非 200 不能充作成功樣本。 | 已確認 |
| `steps[].data.nextTile` | number；1.25、1.44、1.67 | 39/45 | 下一個安全格的提示倍率，不是目前已結算倍率。此版本初始化有 coefficients 表，前端用下一倍率算提示。 | 已確認 |
| `steps[].data.win` | boolean；false、true | 39/45 | openCell 是否安全格（true）；false 且有 endGame 代表踩雷終局，不等於所有訊息的「本局獲利」。 | 已確認 |
| `steps[].data.cashout` | number；0.0、10360.68、119517.85 | 39/45 | 目前可領的總回收，含本金；安全格逐步更新但尚未入帳，踩雷可變 0。 | 已確認 |
| `steps[].data.openCell` | object；{}／[] | 39/45 | 這一步打開的單一格子座標與格號。 | 已確認 |
| `steps[].data.openCell.columns` | integer；1、2、3 | 39/45 | 回應格子的欄，1..5；名稱為複數但值是單一格的欄號。 | 已確認 |
| `steps[].data.openCell.rows` | integer；1、2、3 | 39/45 | 回應格子的列，1..5；名稱為複數但值是單一格的列號。 | 已確認 |
| `steps[].data.openCell.cellNumber` | integer；1、10、11 | 39/45 | 回應格號 1..25；本批等於 (rows−1)×5+columns。 | 已確認 |
| `steps[].data.endGame` | object；{}／[] | 31/45 | 踩雷／autoPlay 的整回合結算物件。 | 已確認 |
| `steps[].data.endGame.mines` | array；{}／[] | 31/45 | 終局才揭示的地雷座標清單；不是下注前就知道的結果。 | 已確認 |
| `steps[].data.endGame.mines[]` | object；{}／[] | 31/45 | 終局才揭示的地雷座標清單；不是下注前就知道的結果。 | 已確認 |
| `steps[].data.endGame.mines[].columns` | integer；1、2、3 | 31/45 | 回應格子的欄，1..5；名稱為複數但值是單一格的欄號。 | 已確認 |
| `steps[].data.endGame.mines[].rows` | integer；1、2、3 | 31/45 | 回應格子的列，1..5；名稱為複數但值是單一格的列號。 | 已確認 |
| `steps[].data.endGame.mines[].cellNumber` | integer；1、10、11 | 31/45 | 回應格號 1..25；本批等於 (rows−1)×5+columns。 | 已確認 |
| `steps[].data.endGame.betAmount` | number；4500.0 | 31/45 | 終局回報的下注本金，IDR；和開局 bet 對照，不再額外扣一次。 | 已確認 |
| `steps[].data.endGame.code` | integer；200 | 31/45 | 應用層回應碼，200 為成功；非 200 不能充作成功樣本。 | 已確認 |
| `steps[].data.endGame.winAmount` | number；0.0 | 31/45 | 真正終局的總回收，IDR、含本金；cashOutResponse 直接在 data，踩雷／autoPlay 在 endGame。只入帳一次。 | 已確認 |
| `steps[].data.endGame.balance` | number；3092880.0、3097380.0、3101880.0 | 31/45 | 該回應當下的來源 IDR 餘額；mock 只替換本機帳本餘額。 | 已確認 |
| `steps[].data.endGame.multiplier` | number；0.0 | 31/45 | 該訊息階段的顯示／回收倍數；起始為 1，終局為結算倍數。展示有截短，不用它重算精確 winAmount。 | 已確認 |
| `steps[].data.endGame.coefficientSum` | number；0.0 | 31/45 | 服務端終局的有效係數彙總欄；本批 45 個終局均等於 multiplier，不是把開過每格的倍率累加，也不再乘一次派彩。前端未直接讀此鍵，跨模式定義仍保留。 | 可判讀 |
| `steps[].data.endGame.currency` | string；"IDR" | 31/45 | 此訊息的金額幣別，本批 IDR；不是幣別倍率。 | 已確認 |
| `steps[].data.endGame.win` | boolean；false | 31/45 | 整回合終局是否有贏分／成功，不是單格是否安全。 | 已確認 |
| `steps[].data.endGame.isMaxWinAutoCashOut` | boolean；false | 31/45 | 是否因最高贏分限制而自動收款的標記；前端傳入贏分提示。現有樣本都 false，未聲稱觸發過 true。 | 可判讀 |
| `steps[].data.mines` | array；{}／[] | 8/45 | 終局才揭示的地雷座標清單；不是下注前就知道的結果。 | 已確認 |
| `steps[].data.mines[]` | object；{}／[] | 8/45 | 終局才揭示的地雷座標清單；不是下注前就知道的結果。 | 已確認 |
| `steps[].data.mines[].columns` | integer；1、2、3 | 8/45 | 回應格子的欄，1..5；名稱為複數但值是單一格的欄號。 | 已確認 |
| `steps[].data.mines[].rows` | integer；1、2、3 | 8/45 | 回應格子的列，1..5；名稱為複數但值是單一格的列號。 | 已確認 |
| `steps[].data.mines[].cellNumber` | integer；1、10、12 | 8/45 | 回應格號 1..25；本批等於 (rows−1)×5+columns。 | 已確認 |
| `steps[].data.betAmount` | number；4500.0 | 8/45 | 終局回報的下注本金，IDR；和開局 bet 對照，不再額外扣一次。 | 已確認 |
| `steps[].data.winAmount` | number；10360.68、12303.3、22064.83 | 8/45 | 真正終局的總回收，IDR、含本金；cashOutResponse 直接在 data，踩雷／autoPlay 在 endGame。只入帳一次。 | 已確認 |
| `steps[].data.balance` | number；3111834.93、3112295.15、3113655.83 | 8/45 | 該回應當下的來源 IDR 餘額；mock 只替換本機帳本餘額。 | 已確認 |
| `steps[].data.multiplier` | number；1.1、1.67、2.3 | 8/45 | 該訊息階段的顯示／回收倍數；起始為 1，終局為結算倍數。展示有截短，不用它重算精確 winAmount。 | 已確認 |
| `steps[].data.coefficientSum` | number；1.1、1.67、2.3 | 8/45 | 服務端終局的有效係數彙總欄；本批 45 個終局均等於 multiplier，不是把開過每格的倍率累加，也不再乘一次派彩。前端未直接讀此鍵，跨模式定義仍保留。 | 可判讀 |
| `steps[].data.currency` | string；"IDR" | 8/45 | 此訊息的金額幣別，本批 IDR；不是幣別倍率。 | 已確認 |
| `steps[].data.isMaxWinAutoCashOut` | boolean；false | 8/45 | 是否因最高贏分限制而自動收款的標記；前端傳入贏分提示。現有樣本都 false，未聲稱觸發過 true。 | 可判讀 |
| `spinReq.selectedCells` | array；{}／[] | 6/45 | autoPlay 預先選擇的格子清單，保留順序。 | 已確認 |
| `spinReq.selectedCells[]` | object；{}／[] | 6/45 | autoPlay 預先選擇的格子清單，保留順序。 | 已確認 |
| `spinReq.selectedCells[].index` | number；10.0、11.0、12.0 | 6/45 | autoPlay 預選格的 1 起格號；本批與 (row−1)×5+column 相符。 | 已確認 |
| `spinReq.selectedCells[].row` | number；2.0、3.0、4.0 | 6/45 | 手動／autoPlay 輸入的列，1..5；不是 0 起座標。 | 已確認 |
| `spinReq.selectedCells[].column` | number；1.0、2.0、3.0 | 6/45 | 手動／autoPlay 輸入的欄，1..5；不是 0 起座標。 | 已確認 |
| `data.endGame` | object；{}／[] | 6/45 | 踩雷／autoPlay 的整回合結算物件。 | 已確認 |
| `data.endGame.mines` | array；{}／[] | 6/45 | 終局才揭示的地雷座標清單；不是下注前就知道的結果。 | 已確認 |
| `data.endGame.mines[]` | object；{}／[] | 6/45 | 終局才揭示的地雷座標清單；不是下注前就知道的結果。 | 已確認 |
| `data.endGame.mines[].columns` | integer；1、2、3 | 6/45 | 回應格子的欄，1..5；名稱為複數但值是單一格的欄號。 | 已確認 |
| `data.endGame.mines[].rows` | integer；1、2、3 | 6/45 | 回應格子的列，1..5；名稱為複數但值是單一格的列號。 | 已確認 |
| `data.endGame.mines[].cellNumber` | integer；14、15、16 | 6/45 | 回應格號 1..25；本批等於 (rows−1)×5+columns。 | 已確認 |
| `data.endGame.betAmount` | number；4500.0 | 6/45 | 終局回報的下注本金，IDR；和開局 bet 對照，不再額外扣一次。 | 已確認 |
| `data.endGame.code` | integer；200 | 6/45 | 應用層回應碼，200 為成功；非 200 不能充作成功樣本。 | 已確認 |
| `data.endGame.winAmount` | number；0.0、7548.49、8806.57 | 6/45 | 真正終局的總回收，IDR、含本金；cashOutResponse 直接在 data，踩雷／autoPlay 在 endGame。只入帳一次。 | 已確認 |
| `data.endGame.balance` | number；3111739.7、3111933.13、3113384.64 | 6/45 | 該回應當下的來源 IDR 餘額；mock 只替換本機帳本餘額。 | 已確認 |
| `data.endGame.multiplier` | number；0.0、1.67、1.95 | 6/45 | 該訊息階段的顯示／回收倍數；起始為 1，終局為結算倍數。展示有截短，不用它重算精確 winAmount。 | 已確認 |
| `data.endGame.coefficientSum` | number；0.0、1.67、1.95 | 6/45 | 服務端終局的有效係數彙總欄；本批 45 個終局均等於 multiplier，不是把開過每格的倍率累加，也不再乘一次派彩。前端未直接讀此鍵，跨模式定義仍保留。 | 可判讀 |
| `data.endGame.currency` | string；"IDR" | 6/45 | 此訊息的金額幣別，本批 IDR；不是幣別倍率。 | 已確認 |
| `data.endGame.win` | boolean；false、true | 6/45 | 整回合終局是否有贏分／成功，不是單格是否安全。 | 已確認 |
| `data.endGame.isMaxWinAutoCashOut` | boolean；false | 6/45 | 是否因最高贏分限制而自動收款的標記；前端傳入贏分提示。現有樣本都 false，未聲稱觸發過 true。 | 可判讀 |

## 怎麼讀一局

- 外層版本、單號、來源幣別用來管理回放，不是開獎參數。
- 先看 spinReq，再依記錄順序看 steps/substeps，最後才看真正的終局與入帳。
- 中途可領金額、終局回收與錢包餘額分開；不把中途值逐步加總。
- 未知／不確定的旗標原樣保留；缺省不是 0 或 false，不用別款欄位補上。

## 可查核依據

- INTERFACE.md／原始實包與 adapter
- 原始 160.*.js showWinToast、766.*.js toast payload
- 原始 160.*.js：continueGame/updatePayout；已保存 init.gameConfig.coefficients
- 本款 adapter/capture 建立的外層欄位；與原始包對照

詳細時序、修改範例與已覆蓋模式請看 [INTERFACE.md](INTERFACE.md)。逐欄清單與原始 math 的 SHA256 在 `../analysis/field_audit.json`；本次不改逐局 JSON、不改 schema／adapter／mock，也未新增轉局。
