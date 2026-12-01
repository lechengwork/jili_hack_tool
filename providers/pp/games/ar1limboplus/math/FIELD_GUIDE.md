# PP 瞬击行者+ 欄位速查

這份表解釋已抓到的 gameplay math，包含工具外層、原始輸入、結果與子步驟。用途是看懂資料及維護 adapter/mock；不推導機率，也不把「列出所有欄位」說成所有規則都已驗證。

目前 10 回合、50 個欄位路徑，全部列出。已確認＝實包／前端或工具實作有直接依據；可判讀＝用途明確但完整跨模式定義未驗證；待確認細節＝仍不能唯一命名，原樣保留。

同名欄位在不同訊息階段可能不同，請看完整路徑。`[]` 是陣列元素，不是另一個封包鍵；表中 integer/number 是現有 JSON 觀察型別，原始 SFS／form 詞法另由 wire 保存。

| 欄位路徑 | 型別／例值 | 出現回合 | 大概用途 | 依據程度 |
| --- | --- | --- | --- | --- |
| `schema_version` | integer；1 | 10/10 | 本機 math 介面格式版本；不是遊戲服務端版本。 | 已確認 |
| `round_id` | string；識別／種子文字（例值省略） | 10/10 | 本回合識別字串；PP 是 rid，INOUT 是已對回歷史的原始 UUID。不可轉浮點數。 | 已確認 |
| `currency` | string；"IDR" | 10/10 | 本檔來源幣別；所有金額以該幣別解讀，不能混幣別加總。 | 已確認 |
| `spinReq` | object；{}／[] | 10/10 | 原始輸入物件；欄位依這個動作解讀。 | 已確認 |
| `spinReq.action` | string；"doBet" | 10/10 | 協定動作：doBet 開局下注；doCollect 領取待收款。 | 已確認 |
| `spinReq.symbol` | string；"ar1limboplus" | 10/10 | 原始遊戲代碼 ar1limboplus。 | 已確認 |
| `spinReq.c` | integer；2000 | 10/10 | 本次單位下注金額，來源 IDR；樣本 l=1 時實扣 2000。不要任意套小數位縮放。 | 已確認 |
| `spinReq.l` | integer；1 | 10/10 | 原始下注組態參數；本批固定 1，和 c 共同構成已抓取輸入。完整值域未驗證。 | 可判讀 |
| `spinReq.inp` | integer；200 | 10/10 | 選定目標倍率 ×100；200 表示 2.00 倍。 | 已確認 |
| `spinReq.index` | integer；11、13、14 | 10/10 | 請求／回應的通訊序列欄，不能作局號或機率結果；回放要維持當前連線序列。 | 已確認 |
| `spinReq.counter` | integer；13、17、21 | 10/10 | 通訊／狀態計數，請求與回應不保證相等；不是下注額、倍率或局號。 | 可判讀 |
| `spinReq.repeat` | integer；0 | 10/10 | 重複／重送控制欄，本批正常請求皆 0，非 0 流程未驗證。 | 可判讀 |
| `data` | object；{}／[] | 10/10 | 該訊息的原始應用層結果；逐欄位說明見子路徑。 | 已確認 |
| `data.tw` | integer；0、4000 | 10/10 | 本回合總回收／贏分（含本金）；中獎樣本 4000，未中獎 0，入帳仍需看 doCollect。 | 已確認 |
| `data.rid` | string；"929777424000"、"929777464000"、"929777481000" | 10/10 | 伺服器原始回合單號，字串；對應檔名與 round_id。 | 已確認 |
| `data.trail` | object；{}／[] | 10/10 | PP trail 原字串拆出的具名結果資料；原始詞法仍在 wire。 | 已確認 |
| `data.trail.rm` | number；1.14、1.22、1.25 | 10/10 | 本局伺服器結果倍率，前端用於顯示與結果演出；不是玩家設定的目標倍率。 | 已確認 |
| `data.trail.tr_rtp` | number；97.5 | 10/10 | 來源配置的 RTP 標記值，本版 97.5；不是本批樣本計算結果，不用它反推開獎。 | 可判讀 |
| `data.balance` | integer；3174380、3176380、3178380 | 10/10 | 回應當下的錢包餘額；中獎 doBet 時尚未加待領派彩，doCollect 後才入帳。 | 已確認 |
| `data.index` | integer；11、13、14 | 10/10 | 請求／回應的通訊序列欄，不能作局號或機率結果；回放要維持當前連線序列。 | 已確認 |
| `data.balance_cash` | integer；3174380、3176380、3178380 | 10/10 | 現金餘額分項，本批等於 balance；不要再與 balance 相加。 | 已確認 |
| `data.balance_bonus` | integer；0 | 10/10 | 獎勵／紅利餘額分項，本批均 0；非 0 規則未實測。 | 可判讀 |
| `data.na` | string；"bt"、"c" | 10/10 | 下一步協定動作：bt 可再下注，c 表示須 doCollect。 | 已確認 |
| `data.stime` | integer；1794794447540、1794794456741、1794794461025 | 10/10 | 服務端回應時間戳，Unix 毫秒；非開獎倍率。 | 已確認 |
| `data.c` | integer；2000 | 10/10 | 本次單位下注金額，來源 IDR；樣本 l=1 時實扣 2000。不要任意套小數位縮放。 | 已確認 |
| `data.sver` | integer；5 | 10/10 | 服務端回應／協定版本標記，本批 5；不是倍數或派彩。 | 可判讀 |
| `data.counter` | integer；10、14、18 | 10/10 | 通訊／狀態計數，請求與回應不保證相等；不是下注額、倍率或局號。 | 可判讀 |
| `data.ntp` | integer；-2000、-4000、0 | 10/10 | Net Position：遊戲工作階段累計淨輸贏的顯示值；下注扣本金、領款加回收，可為負。不是本局派彩。 | 已確認 |
| `data.l` | integer；1 | 10/10 | 原始下注組態參數；本批固定 1，和 c 共同構成已抓取輸入。完整值域未驗證。 | 可判讀 |
| `data.w` | integer；0、4000 | 10/10 | 本次回應的贏分欄；此款樣本等於 tw，不是額外再派一次。 | 已確認 |
| `data.dp_mu` | integer；2 | 5/10 | 中獎附帶的倍率資料；本批為 2，與 inp/100 相符。是否對所有玩法都等於目標倍率未確認。 | 可判讀 |
| `data.dp_w` | integer；4000 | 5/10 | 中獎附帶的派彩金額資料；本批等於 tw/w=4000，沒有另一筆額外派彩。 | 可判讀 |
| `data.dp_c` | integer；1 | 5/10 | 與 dp_mu/dp_w 同時出現的附加派彩標記／計數候選；本批恆為 1。可原樣帶回，但無法只靠目前資料區分旗標或次數。 | 待確認細節 |
| `settlement` | object；{}／[] | 5/10 | PP 中獎後的獨立 doCollect 交換，不是新局。 | 已確認 |
| `settlement.spinReq` | object；{}／[] | 5/10 | 原始輸入物件；欄位依這個動作解讀。 | 已確認 |
| `settlement.spinReq.symbol` | string；"ar1limboplus" | 5/10 | 原始遊戲代碼 ar1limboplus。 | 已確認 |
| `settlement.spinReq.action` | string；"doCollect" | 5/10 | 協定動作：doBet 開局下注；doCollect 領取待收款。 | 已確認 |
| `settlement.spinReq.index` | integer；10、12、4 | 5/10 | 請求／回應的通訊序列欄，不能作局號或機率結果；回放要維持當前連線序列。 | 已確認 |
| `settlement.spinReq.counter` | integer；11、15、19 | 5/10 | 通訊／狀態計數，請求與回應不保證相等；不是下注額、倍率或局號。 | 可判讀 |
| `settlement.spinReq.repeat` | integer；0 | 5/10 | 重複／重送控制欄，本批正常請求皆 0，非 0 流程未驗證。 | 可判讀 |
| `settlement.data` | object；{}／[] | 5/10 | 該訊息的原始應用層結果；逐欄位說明見子路徑。 | 已確認 |
| `settlement.data.balance` | integer；3178380、3180380、3182380 | 5/10 | 回應當下的錢包餘額；中獎 doBet 時尚未加待領派彩，doCollect 後才入帳。 | 已確認 |
| `settlement.data.index` | integer；10、12、4 | 5/10 | 請求／回應的通訊序列欄，不能作局號或機率結果；回放要維持當前連線序列。 | 已確認 |
| `settlement.data.balance_cash` | integer；3178380、3180380、3182380 | 5/10 | 現金餘額分項，本批等於 balance；不要再與 balance 相加。 | 已確認 |
| `settlement.data.balance_bonus` | integer；0 | 5/10 | 獎勵／紅利餘額分項，本批均 0；非 0 規則未實測。 | 可判讀 |
| `settlement.data.na` | string；"bt" | 5/10 | 下一步協定動作：bt 可再下注，c 表示須 doCollect。 | 已確認 |
| `settlement.data.stime` | integer；1794794457804、1794794461715、1794794464332 | 5/10 | 服務端回應時間戳，Unix 毫秒；非開獎倍率。 | 已確認 |
| `settlement.data.sver` | integer；5 | 5/10 | 服務端回應／協定版本標記，本批 5；不是倍數或派彩。 | 可判讀 |
| `settlement.data.counter` | integer；12、16、20 | 5/10 | 通訊／狀態計數，請求與回應不保證相等；不是下注額、倍率或局號。 | 可判讀 |
| `settlement.data.ntp` | integer；0、2000、4000 | 5/10 | Net Position：遊戲工作階段累計淨輸贏的顯示值；下注扣本金、領款加回收，可為負。不是本局派彩。 | 已確認 |

## 怎麼讀一局

- 外層版本、單號、來源幣別用來管理回放，不是開獎參數。
- 先看 spinReq，再依記錄順序看 steps/substeps，最後才看真正的終局與入帳。
- 中途可領金額、終局回收與錢包餘額分開；不把中途值逐步加總。
- 未知／不確定的旗標原樣保留；缺省不是 0 或 false，不用別款欄位補上。

## 可查核依據

- INTERFACE.md／原始實包與 adapter
- logo_info.js：NetPositionFOX；15 筆有序 bet/collect 帳本差額
- 原始 build.js：Limbo_BetManager.OnSpinResponseReceived
- 原始 build.js：Limbo_BetManager.SendBetRequest
- 本款 adapter/capture 建立的外層欄位；與原始包對照

詳細時序、修改範例與已覆蓋模式請看 [INTERFACE.md](INTERFACE.md)。逐欄清單與原始 math 的 SHA256 在 `../analysis/field_audit.json`；本次不改逐局 JSON、不改 schema／adapter／mock，也未新增轉局。
