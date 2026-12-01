# INOUT MegaBlock 欄位速查

這份表解釋已抓到的 gameplay math，包含工具外層、原始輸入、結果與子步驟。用途是看懂資料及維護 adapter/mock；不推導機率，也不把「列出所有欄位」說成所有規則都已驗證。

目前 10 回合、68 個欄位路徑，全部列出。已確認＝實包／前端或工具實作有直接依據；可判讀＝用途明確但完整跨模式定義未驗證；待確認細節＝仍不能唯一命名，原樣保留。

同名欄位在不同訊息階段可能不同，請看完整路徑。`[]` 是陣列元素，不是另一個封包鍵；表中 integer/number 是現有 JSON 觀察型別，原始 SFS／form 詞法另由 wire 保存。

| 欄位路徑 | 型別／例值 | 出現回合 | 大概用途 | 依據程度 |
| --- | --- | --- | --- | --- |
| `schema_version` | integer；1 | 10/10 | 本機 math 介面格式版本；不是遊戲服務端版本。 | 已確認 |
| `provider` | string；"INOUT" | 10/10 | 本機紀錄的供應商名稱。 | 已確認 |
| `game_code` | string；"megablock" | 10/10 | 已核對的供應商原始遊戲代碼；不是 CMS 平台 ID。 | 已確認 |
| `round_id` | string；識別／種子文字（例值省略） | 10/10 | 本回合識別字串；PP 是 rid，INOUT 是已對回歷史的原始 UUID。不可轉浮點數。 | 已確認 |
| `round_id_source` | string；識別／種子文字（例值省略） | 10/10 | 工具記錄的單號取得／關聯依據，不是隨機結果。 | 已確認 |
| `server_round_id` | string；識別／種子文字（例值省略） | 10/10 | 已核對的官網歷史原始單號，與 round_id 一致。 | 已確認 |
| `currency` | string；"USD" | 10/10 | 本檔來源幣別；所有金額以該幣別解讀，不能混幣別加總。 | 已確認 |
| `complete` | boolean；true | 10/10 | 工具判定本回合已有終局；false 代表仍在進行，不是錯誤或輸掉。 | 已確認 |
| `spinReq` | object；{}／[] | 10/10 | 原始輸入物件；欄位依這個動作解讀。 | 已確認 |
| `spinReq.action` | string；"play" | 10/10 | 本次原始動作。MegaBlock：play/step/payout；兩款 Chicken Road：bet/step/withdraw。 | 已確認 |
| `spinReq.payload` | object；{}／[] | 10/10 | 此動作的原始參數物件。 | 已確認 |
| `spinReq.payload.amount` | number；0.12 | 10/10 | MegaBlock 下注輸入，JSON 數字、USD 幣值；本批 0.12。不是乘 100 的整數。 | 已確認 |
| `spinReq.payload.currency` | string；"USD" | 10/10 | 本檔來源幣別；所有金額以該幣別解讀，不能混幣別加總。 | 已確認 |
| `spinReq.payload.value` | object；{}／[] | 10/10 | MegaBlock play 的玩法參數，本批只有 difficulty。 | 已確認 |
| `spinReq.payload.value.difficulty` | string；"DAREDEVIL"、"EASY"、"HARD" | 10/10 | 難度模式：EASY、MEDIUM、HARD、DAREDEVIL。Road 畫面 Hardcore 對應 DAREDEVIL。 | 已確認 |
| `data` | object；{}／[] | 10/10 | 該訊息的原始應用層結果；逐欄位說明見子路徑。 | 已確認 |
| `data.status` | string；"lose"、"win" | 10/10 | MegaBlock 局內狀態：in-game 仍進行、win 收款完成、lose 輸掉。兩款 Chicken Road 沒有此欄。 | 已確認 |
| `data.bet` | object；{}／[] | 10/10 | MegaBlock 回應的本金與幣別描述，不是另一筆下注。 | 已確認 |
| `data.bet.amount` | string；"0.12" | 10/10 | MegaBlock 回應中的本金字串，來源 USD，本批 "0.12"；不是再次下注或額外派彩。 | 已確認 |
| `data.bet.currency` | string；"USD" | 10/10 | 本檔來源幣別；所有金額以該幣別解讀，不能混幣別加總。 | 已確認 |
| `data.bet.decimalPlaces` | integer；2 | 10/10 | 該幣別顯示小數位，本批 USD=2；不是把已給的金額再除 100。 | 已確認 |
| `data.isFinished` | boolean；true | 10/10 | 服務端是否已結束這一局；中途 step=false，終局才 true。 | 已確認 |
| `data.isWin` | boolean；false、true | 10/10 | 終局是否中獎／成功收款；未出現不能自行當作 false 終局。 | 已確認 |
| `data.coeff` | integer/number；0、1.01、1.04 | 10/10 | 當前可收款／終局回收倍數（含本金）；開局與落敗為 0。MegaBlock 用數字，Chicken Road 用字串。 | 已確認 |
| `data.winAmount` | string；"0"、"0.12"、"0.13" | 10/10 | 中途為當下可領金額，終局為總回收；只在真正結束時入帳一次，不能把各步相加。 | 已確認 |
| `data.difficulty` | string；"DAREDEVIL"、"EASY"、"HARD" | 10/10 | 難度模式：EASY、MEDIUM、HARD、DAREDEVIL。Road 畫面 Hardcore 對應 DAREDEVIL。 | 已確認 |
| `data.lineNumber` | integer；0、1、2 | 10/10 | 從 0 起的步／路段索引；0 是第一步，不是第 0 局。開局尚未回傳時不能強補。 | 已確認 |
| `data.collisionPositions` | array；{}／[] | 10/10 | 終局揭示的碰撞／危險落點索引清單。這批輸局最小值=最後 lineNumber、收款時最小值在其後；可判讀為路徑結果／演出資料，完整陣列生成規則未推導，不當盤面倍率。 | 可判讀 |
| `data.collisionPositions[]` | integer；0、1、10 | 10/10 | 終局揭示的碰撞／危險落點索引清單。這批輸局最小值=最後 lineNumber、收款時最小值在其後；可判讀為路徑結果／演出資料，完整陣列生成規則未推導，不當盤面倍率。 | 可判讀 |
| `finishReq` | object；{}／[] | 10/10 | 與頂層 data 對應的最後一筆原始請求。 | 已確認 |
| `finishReq.action` | string；"payout"、"step" | 10/10 | 本次原始動作。MegaBlock：play/step/payout；兩款 Chicken Road：bet/step/withdraw。 | 已確認 |
| `finishReq.payload` | object；{}／[] | 5/10 | 此動作的原始參數物件。 | 已確認 |
| `finishReq.payload.lineNumber` | integer；0、1、2 | 5/10 | 從 0 起的步／路段索引；0 是第一步，不是第 0 局。開局尚未回傳時不能強補。 | 已確認 |
| `substeps` | array；{}／[] | 10/10 | 最終結果之前的有序交換；含開局，不重複放最後結果。 | 已確認 |
| `substeps[]` | object；{}／[] | 10/10 | 最終結果之前的有序交換；含開局，不重複放最後結果。 | 已確認 |
| `substeps[].spinReq` | object；{}／[] | 10/10 | 原始輸入物件；欄位依這個動作解讀。 | 已確認 |
| `substeps[].spinReq.action` | string；"play"、"step" | 10/10 | 本次原始動作。MegaBlock：play/step/payout；兩款 Chicken Road：bet/step/withdraw。 | 已確認 |
| `substeps[].spinReq.payload` | object；{}／[] | 10/10 | 此動作的原始參數物件。 | 已確認 |
| `substeps[].spinReq.payload.amount` | number；0.12 | 10/10 | MegaBlock 下注輸入，JSON 數字、USD 幣值；本批 0.12。不是乘 100 的整數。 | 已確認 |
| `substeps[].spinReq.payload.currency` | string；"USD" | 10/10 | 本檔來源幣別；所有金額以該幣別解讀，不能混幣別加總。 | 已確認 |
| `substeps[].spinReq.payload.value` | object；{}／[] | 10/10 | MegaBlock play 的玩法參數，本批只有 difficulty。 | 已確認 |
| `substeps[].spinReq.payload.value.difficulty` | string；"DAREDEVIL"、"EASY"、"HARD" | 10/10 | 難度模式：EASY、MEDIUM、HARD、DAREDEVIL。Road 畫面 Hardcore 對應 DAREDEVIL。 | 已確認 |
| `substeps[].data` | object；{}／[] | 10/10 | 該訊息的原始應用層結果；逐欄位說明見子路徑。 | 已確認 |
| `substeps[].data.status` | string；"in-game" | 10/10 | MegaBlock 局內狀態：in-game 仍進行、win 收款完成、lose 輸掉。兩款 Chicken Road 沒有此欄。 | 已確認 |
| `substeps[].data.bet` | object；{}／[] | 10/10 | MegaBlock 回應的本金與幣別描述，不是另一筆下注。 | 已確認 |
| `substeps[].data.bet.amount` | string；"0.12" | 10/10 | MegaBlock 回應中的本金字串，來源 USD，本批 "0.12"；不是再次下注或額外派彩。 | 已確認 |
| `substeps[].data.bet.currency` | string；"USD" | 10/10 | 本檔來源幣別；所有金額以該幣別解讀，不能混幣別加總。 | 已確認 |
| `substeps[].data.bet.decimalPlaces` | integer；2 | 10/10 | 該幣別顯示小數位，本批 USD=2；不是把已給的金額再除 100。 | 已確認 |
| `substeps[].data.isFinished` | boolean；false | 10/10 | 服務端是否已結束這一局；中途 step=false，終局才 true。 | 已確認 |
| `substeps[].data.coeff` | integer/number；0、1.01、1.04 | 10/10 | 當前可收款／終局回收倍數（含本金）；開局與落敗為 0。MegaBlock 用數字，Chicken Road 用字串。 | 已確認 |
| `substeps[].data.winAmount` | string；"0"、"0.12"、"0.13" | 10/10 | 中途為當下可領金額，終局為總回收；只在真正結束時入帳一次，不能把各步相加。 | 已確認 |
| `substeps[].data.difficulty` | string；"DAREDEVIL"、"EASY"、"HARD" | 10/10 | 難度模式：EASY、MEDIUM、HARD、DAREDEVIL。Road 畫面 Hardcore 對應 DAREDEVIL。 | 已確認 |
| `substeps[].spinReq.payload.lineNumber` | integer；0、1 | 8/10 | 從 0 起的步／路段索引；0 是第一步，不是第 0 局。開局尚未回傳時不能強補。 | 已確認 |
| `substeps[].data.lineNumber` | integer；0、1 | 8/10 | 從 0 起的步／路段索引；0 是第一步，不是第 0 局。開局尚未回傳時不能強補。 | 已確認 |
| `capture_round_id` | string；識別／種子文字（例值省略） | 10/10 | 本機 session＋成功開局序號，不是伺服器原始單號。 | 已確認 |
| `fairness` | object；{}／[] | 10/10 | 歷史附帶的公平性資訊，不是機率模型或登入資料。 | 已確認 |
| `fairness.decimal` | string；"1.1474175481851461e+154"、"1.3062590358252176e+154"、"1.5073077512511147e+153" | 10/10 | combinedHash 的十六進位整數轉成 JavaScript Number 後的十進位字串；30/30 筆相符。這個近似表示會損失整數精度，不是金額／倍率，也不能還原完整 hash。 | 已確認 |
| `fairness.clientSeed` | string；識別／種子文字（例值省略） | 10/10 | 客戶端公平性種子文字，不是登入 token；與其他公平性資料一起作事後查核。 | 已確認 |
| `fairness.serverSeed` | string；識別／種子文字（例值省略） | 10/10 | 本局完成後歷史揭示的伺服器公平性種子，不是登入憑證。 | 已確認 |
| `fairness.combinedHash` | string；識別／種子文字（例值省略） | 10/10 | 公平性頁顯示的組合雜湊值；可辨識其用途，但串接順序／nonce 等生成細節未作推導。 | 可判讀 |
| `fairness.hashedServerSeed` | string；識別／種子文字（例值省略） | 10/10 | serverSeed 的 SHA512 摘要；現有 30 局都已核對相等。不是應用層封包簽章。 | 已確認 |
| `history` | object；{}／[] | 10/10 | 已對回單號的歷史結算快照，不重複入帳。 | 已確認 |
| `history.createdAt` | string；"2026-11-16T03:16:22.422Z"、"2026-11-16T03:19:36.008Z"、"2026-11-16T03:19:36.951Z" | 10/10 | 歷史紀錄建立時間，UTC ISO8601；這批在 bet/play 發送到 ACK 的時間窗內，供局號關聯，不當作收款完成時間。 | 已確認 |
| `history.betAmount` | number；0.12 | 10/10 | 歷史所記的本局本金，來源 USD，與開局請求核對。 | 已確認 |
| `history.win` | integer/number；0、0.12、0.13 | 10/10 | 歷史所記終局總回收，與 data.winAmount 核對；不是另發一筆錢。 | 已確認 |
| `history.withdrawCoeff` | integer/number；0、1.01、1.04 | 10/10 | 歷史終局／收款倍數，本批與終局 coeff 一致，落敗為 0。 | 可判讀 |
| `history.gameMeta` | object；{}／[] | 10/10 | 歷史的遊戲專屬附加資訊。 | 已確認 |
| `history.gameMeta.coeff` | string；"0"、"1.01"、"1.04" | 10/10 | gameMeta 中保存的結果倍數字串，本批和終局 coeff 對應。 | 可判讀 |

## 怎麼讀一局

- 外層版本、單號、來源幣別用來管理回放，不是開獎參數。
- 先看 spinReq，再依記錄順序看 steps/substeps，最後才看真正的終局與入帳。
- 中途可領金額、終局回收與錢包餘額分開；不把中途值逐步加總。
- 未知／不確定的旗標原樣保留；缺省不是 0 或 false，不用別款欄位補上。

## 可查核依據

- INTERFACE.md／原始實包與 adapter
- 本機原生 JavaScript Number(BigInt("0x"+hash)) 與 30 筆來源字串交叉核對
- 本款 adapter/capture 建立的外層欄位；與原始包對照
- 本款獨立 10 局檢查；保留完整清單，不套另一款生成規則

詳細時序、修改範例與已覆蓋模式請看 [INTERFACE.md](INTERFACE.md)。逐欄清單與原始 math 的 SHA256 在 `../analysis/field_audit.json`；本次不改逐局 JSON、不改 schema／adapter／mock，也未新增轉局。
