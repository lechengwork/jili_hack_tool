# Go Rush crashmath（平台4104／JILI224）

**機台 4104 的爆點數學引擎**，獨立 Go module，對照七上七下的 `games/124/dicemath/`。零外部依賴，Go 1.21+。爆點分布照公司小飛機 aviator 5102（`math-go/lc-game-math-slot/lib/aviator/game/g5102`），唯一差別是不截到小數兩位。它不是原廠演算法，也沒有用16局樣本擬合機率。

## 爆點分布

支援版本：`0800, 0920, 0960, 0970, 1050`（照 5102）。未知版本回 `ErrUnsupportedVersion`，不會換成其他版本。

每局步驟（`game/crash_math.go` → `Generate`）：

1. 取 50-bit 亂數 r ∈ [0, 2^50)，`EndRate = RTP × 2^50 / (2^50 − r)`。基礎分布 `P(EndRate > x) = RTP / x`。
2. 小於 1 記為 1（即爆，機率 1 − RTP）。
3. 超過上限 500,007.15 記為上限。
4. 高倍率打折：依 50、100、500、1000 倍由低到高，爆點超過該倍率時再抽一次亂數，以替換機率壓回該倍率。替換機率算法照 5102：`reject_i = 1 − GuaranteeRTP_i / RTP`，`trigger_i = reject_i − reject_{i−1}`。
5. 不截位，回傳完整 float64。

| 版本 | 1~50 倍 | 50~100 | 100~500 | 500~1000 | 1000 倍以上 |
| --- | --- | --- | --- | --- | --- |
| 0800 | 80% | 79% | 76% | 73% | 63% |
| 0920 | 92% | 91% | 88% | 85% | 75% |
| 0960 | 96% | 95% | 92% | 89% | 79% |
| 0970 | 97% | 96% | 93% | 90% | 80% |
| 1050 | 105% | 104% | 101% | 98% | 88% |

表中是 5102 的設計值（`GuaranteeRTPs`）。5102 的替換機率公式是近似，100 倍以上各級實際 RTP 略高於設計值，例如 0970 在 100~500 倍為 93.03%、500~1000 倍為 90.15%、1000 倍以上為 80.86%。精確值由 `game.TheoryRTP` 計算，5102 自己的模擬報表也是同樣偏差。1050 的最低爆點是 1.05，兌現倍率低於 1.05 時每局都贏，RTP 等於兌現倍率。

地區最高倍率（原廠一般 500、葡萄牙 100）、`FlyEnd.isMax` 與顯示截位由後端處理，見 [INTEGRATION.md](INTEGRATION.md)「後端處理事項」。

## 為什麼不截兩位

5102 截到兩位，且它的模擬器把「兌現倍率等於爆點」算贏。本合約規定等於算輸。截兩位加等於算輸時，設 x 倍兌現要爆點 ≥ x + 0.01 才贏，RTP 變成 `RTP × x / (x + 0.01)`，例如 0970 在 1.01 倍只有 96.05%。保留完整精度後，嚴格小於規則下每個兌現點都精確等於上表。

## Server 只呼叫一個函式

```go
import (
    "crashmath/entity/result"
    "crashmath/game/g4104"
)

// 每個房間／母局只呼叫一次；不是每帳號、每下注區或每次重連呼叫。
out, err := g4104.GetCrashResult(&result.CrashInput{
    Version: approvedVersion,
})
if err != nil {
    // 不開啟這一局下注；告警。不要重抽直到有結果，不補固定／均勻結果。
    return err
}
// 按 round ID 持久保存 out.EndRate，再開放這一局下注。
// 這個值先留在 server，不提前發送給玩家。
```

輸入只有 `Version`（機率定義的設定ID），輸出只有 `EndRate float64`（**未截位的本局爆點**）。不傳玩家下注、餘額、幣別、兌現時間或帳號；它們不決定這個新架構的共同爆點。這是我們專案的設計約定，不代表已從單帳號實包證明原廠跨帳號共局。

## 檔案

| 路徑 | 內容 |
| --- | --- |
| `game/crash_math.go` → `Generate` | 爆點取樣，使用傳入的亂數來源 |
| `game/theory.go` → `TheoryRTP` | 固定兌現倍率的解析 RTP |
| `entity/setting/version_setting.go` | RTP、上下限、`GuaranteeRTPs` 及設定驗證 |
| `game/g4104/setting_4104.go` | 支援版本與各版本數值 |
| `game/generate_test.go` | 固定亂數向量：r=0、r 最大、上限、各級替換、完整精度、亂數故障 |
| `game/g4104/simulation_4104_test.go` | 模擬報表，輸出 `4104_version<ver>.txt` |

測試裡的 `test-only`、上限100是測試資料，不是正式設定。

## 工程整合規則

詳細約定及封包分工看 [INTEGRATION.md](INTEGRATION.md)，完成條件看 [HANDOFF.md](HANDOFF.md)。重點：

- `EndRate` 不先四捨五入／截到兩位；原始 `FlyEnd.endRate` 是double。
- 本專案介面v1明定 **兌現倍率必須嚴格小於爆點**；等於爆點算失敗。這是本次串接規則，不是宣稱原廠未捕獲的同時事件行為。
- 1.00倍爆點先爆炸、不接受該局兌現；同一局多玩家、雙下注區及重連都共用已保存的爆點。
- 倍率上升軌跡、SyncRate、下注／兌現／餘額、局號、時間、排行榜及歷史由server負責；不能把它們各自抽成互不一致的亂數。
- 裝飾演出可獨立產生；mock假玩家／模擬資料要和真實帳本區分。新的公平性hash／種子鏈不由此單值介面提供，不能隨機填字串冒充驗證。
- 這次沒有修改／接線既有 `replay_server.py`；目前是給機率交接的可編譯骨架。

## 本地測試

```sh
cd games/224/crashmath
go test -race ./...
go vet ./...
go build ./...
go run ./examples/server -version 0970         # 印出一個爆點
go run ./examples/server -version not-installed # 回錯誤
# 各版本 1 億局模擬（耗 CPU），產生 game/g4104/4104_version*.txt：
CRASH_SIM=1 go test ./game/g4104/ -run "^Test_RTPConvergence$" -v -timeout 48h
```

`-race` 在 Windows 需要 cgo，可在 macOS／Linux 執行。

原始成對資料仍在 [../math/INTERFACE.md](../math/INTERFACE.md)、`../math/*.json`。本目錄 `examples/captured_end_rates.json` 僅擷取這些既有紀錄的單號／幣別／終點，用來核對型別及精度，**不能作正式亂數池或分布／RTP樣本**。

也可用 `simulator.Run(g4104.GetCrashResult, input, N, target)` 檢查單一固定自動兌現策略。工具使用一單位本金、`target < EndRate`，回收包含本金，沒有計入實際錢包截位、費用、封頂或其他玩法；不自動啟動大量模擬，也不代替解析機率證明。
