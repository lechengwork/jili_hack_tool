# 平台 1840／JILI 686 幸運金幣 Unlimited Fortune™ — 機率介面

逐局檔：`games/686/math/<單號>.json`；結構：`games/686/math_686.proto`；雙向轉換：`games/686/math_adapter.py`（`wire_to_math` / `math_to_wire`）。格式與 573（幸運金幣2）相同慣例：外層 `data / service / totalWin / postMoney / roundIndexV2 / spinReq`，`data` 用原廠欄位名。

## 資料來源與可信度

- 擷取帳號 tryplayer003idr，幣別 **IDR**；session 20261123-131816，98 筆成功 SPIN，全部 Ed25519 驗章，完整回應 payload 與請求 byte round-trip 通過，0 錯誤、0 衝突。
- **欄位編號與型別**：來自本款實包結構（原擷取分支的 `analysis/wire_survey.py`，本次不附私人擷取資料）。
- **欄位名稱**：取自本款原站 fcufProto 字串表，再依同系列 573 原廠 rcProto2 的編號對齊；只有在本款字串表有此名稱、實包型別一致，且數值行為吻合時才採用。686 字串表有 573 的全部同名欄位，只少了 `Extra`、`ScatterMultiplier`、`PlateChangeFlag`，並在 RoundInfo f13 改為本款專有的 `UFCoinResultVec`。
- **與 573 原廠 codec 交叉驗證**（歷史分析腳本 `analysis/compare_573_codec.cjs`，保留結果見 `analysis/codec_573_comparison.json`；本次未重跑 573 codec）：用 573 原始 rcProto2 解 686 的 98 筆實包。沒有 UFCoin 的 96 筆，欄位名稱、數值與重新編碼的位元組全部一致；有 UFCoin 的 2 筆只差 RoundInfo f13（573 為 int32 `PlateChangeFlag`，686 為 `UFCoinResultVec` message），拿掉 f13 後也全部一致。
- `LID`／`RID`／`AckType`／`MaxFlag` 在 686 實包從未出現，編號與型別沿用 573 codec（686 字串表有這些名稱），這部分沒有實包證據。
- 限制：686 原始 decode 表受 Jscrambler 保護，未直接讀取。UFCoin 內部有幾個欄位順序無法確定，維持中性名 `f<N>`（見下）。
- 只用具名欄位重新編碼時，與原包差異只有兩個明確空值欄位（`service`、`spinReq.context`），由 `_wire` 保留。新欄位出現時 adapter 會報錯並保留原包，不會默默丟失。

## 外層

| 欄位 | 型別 | 說明 |
|---|---|---|
| `data` | SpinAck | 本局結果 |
| `service` | bytes | 實包皆為明確空值 |
| `totalWin` | double | 98/98 等於 `data.TotalWin`；只改其中一份會同步另一份，兩份互相矛盾則拒絕 |
| `postMoney` | double | 結算後餘額 |
| `roundIndexV2` | string(uint64) | 單號，尾碼 686 |
| `spinReq.bet` | double | 基本注，本批皆 3,000 IDR |
| `spinReq.purchase` | {f1, selector, amount} | 只出現 1 局：f1=1、amount=180000；連續餘額實扣 = 60 × 基本注 |
| `spinReq.context` | bytes | 實包皆為明確空值 |

`_wire` 是工程用原始位元組（整數陣列）；改具名欄位即生效，未改欄位保持原位元組。

## data（SpinAck）

| 欄位 | 號 | 型別 | 實包觀察 |
|---|---|---|---|
| `RoundQueue[]` | 1 | RoundInfo | 一般局 1 個；Bonus 局 7–8 個 |
| `BonusTotalWin` | 2 | double | 只在 2 局 Bonus 出現，等於 TotalWin |
| `TotalWin` | 3 | double | 98/98 = Σ RoundQueue.RoundWin = 外層 totalWin |
| `RTP` | 4 | double | 98/98 = 0.97 |
| `LID` / `RID` / `AckType` | 5/6/7 | int32 | 本批皆 0（未出現於實包） |

## RoundInfo

| 欄位 | 號 | 型別 | 實包觀察 |
|---|---|---|---|
| `Symbol[]` / `FinalSymbol[]` | 1 / 3 | Column{Col:int32[]} | 每輪 3 個 column；101/111 輪兩者相同 |
| `Mul[]` / `FinalMul[]` | 2 / 4 | ColumnM{Col:double[]} | 對應的倍數格 |
| `AwardDataVec[]` | 5 | AwardData{Atype, Index, Symbol, Pos: int32; Mul, Win: double} | 111/111 輪 Σ Win = RoundWin |
| `RoundWin` | 6 | double | 本輪贏分 |
| `PotList[]` | 7 | PotSymbol{Pos, Symbol: int32; Mul: double} | |
| `BonusRemainRound` | 8 | int32 | Bonus 中 3→2→1，命中後回到 3 |
| `BonusTotalRound` | 9 | int32 | Bonus 中 0,1,2,3… 遞增 |
| `GetBonus` | 10 | bool | Bonus 第一輪為 true |
| `AwardTypeFlag` | 11 | int32 | 一般 4；Bonus 8；另見 16/17/18/40 |
| `MaxFlag` | 12 | bool | 本批未出現 |
| `UFCoinResultVec[]` | 13 | UFCoinResult | 2 局一般局出現（686 專有） |

## UFCoin（686 專有）

名稱依據：本款字串表的候選名，加上 replay 改值看畫面的測試（2026-11-23，原擷取工作區 `ui_field_test.py`／`analysis/ui_tests/`；本次未重跑畫面測試）與實包數值關係。

| 欄位 | 號 | 型別 | 依據 |
|---|---|---|---|
| `UFCoinResult.SourcePos` | 1 | int32 | 等於觸發符號 13 的位置（Col×3+Row），2 局皆吻合 |
| `UFCoinResult.Rounds[]` | 2 | UFCoinRound | 該型別唯一的陣列欄位 |
| `UFCoinResult.TotalMult` | 3 | double | = 全部真硬幣 CoinID 加總（69、71）；71×3,000 = 213,000 與畫面總計一致 |
| `UFCoinResult.f4` | 4 | int32 | **未確認**；2 局皆 8（=硬幣數），候選 CoinCount |
| `UFCoinResult.f5` | 5 | int32 | **未確認**；2 局皆 3，候選 MaxRow |
| `UFCoinResult.Coins[]` | 6 | UFCoinPosition | = 各回合 NewCoins 的聯集（最終盤面） |
| `UFCoinRound.RemainRounds` | 1 | int32 | 3→2→1→0，有新硬幣重置為 3，與畫面倒數規則相同；畫面燈號由前端自行計算、不讀此欄（改值測試無變化） |
| `UFCoinRound.UnlockedStage` | 2 | int32 | 畫面測試：此值遞增的回合才解鎖新列；全部固定為 2 時列不再解鎖。解鎖門檻累積 3／7／10 枚 |
| `UFCoinRound.NewCoins[]` | 3 | UFCoinPosition | 畫面：本回合落下並留在盤面計分的硬幣 |
| `UFCoinRound.FakeCoins[]` | 4 | UFCoinPosition | 畫面：值 100 的硬幣以 MAJOR 顯示在未解鎖列，不計分 |
| `UFCoinPosition.Col` | 1 | int32 | 畫面：0 左軸、2 右軸 |
| `UFCoinPosition.Row` | 2 | int32 | 畫面：0 為最下列，往上遞增 |
| `UFCoinPosition.CoinID` | 3 | double | 畫面：硬幣倍數（×基本注）：2→6,000、3→9,000、10→30,000、15→MINI 45,000、25→MINOR、100→MAJOR。名稱取自字串表唯一的 number 型候選 |

## 樣本涵蓋與缺口

- 一般 97 局：1 局 Bonus（8 輪，GetBonus），2 局含 UFCoin 結果；內購 1 局（60 倍實扣，含 7 輪 Bonus）。
- 未見 extra bet；本款字串表也沒有 `Extra` 欄位。
- 待補：UFCoinResult f4／f5 的原名（畫面測試可能無法區分，需更多不同值的樣本），`AwardTypeFlag` 各值意義，`MaxFlag` 與 `LID`／`RID`／`AckType` 的實際值。

## 本次 master 交付核對（2026-12-02）

平台 1840 對應 JILI 原始 ID 686，英文名 Fortune Coins Unlimited Fortune™。98 筆 math、proto 與 adapter 採用原擷取分支暫存的後續欄位命名版本，包含兩筆 UFCoin math 更新；逐筆輸出的完整應用層 bytes 仍與原始成功 SPIN 相同，未改寫原局結果。完整回應與內嵌請求 byte round-trip、math→wire→math 均為 98/98；proto 與 adapter schema 一致。驗證摘要與逐檔 SHA256 見 `../math_handoff_validation.json`。原始 session、登入票證及金鑰不隨交付上傳。

在專案根目錄執行 `python3 -B games/686/verify_math.py` 可離線核對交付清單、SHA256、完整 payload 與 proto。此為 math 交付驗證；未重驗素材、瀏覽器演出、DEV／QA 或 Windows。
