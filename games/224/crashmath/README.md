# Go Rush crashmath（平台4104／JILI224）

**給機率團隊填寫的獨立 Go module**，對照七上七下的 `games/124/dicemath/`。零外部依賴，Go 1.21+。目前只有穩定介面、保護、亂數來源、測試骨架及策略模擬工具，**沒有實作任何爆點分布或正式版本**。它不是原廠演算法，也沒有用16局樣本擬合機率。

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

## 機率請填這裡

| 路徑 | 要完成的內容 |
| --- | --- |
| `game/crash_math.go` → `Generate` | 正式版本的爆點分布、邊界與取樣；使用傳入的亂數來源，回傳 raw EndRate |
| `entity/setting/version_setting.go` | 必要的權重／公式參數，可擴充欄位；保留明確的最低／最高爆點與設定驗證 |
| `game/g4104/setting_4104.go` → `VersionSettings` | 實際支援版本、上下限及參數；不得從版本字串自行推算RTP |
| 機率單元測試與分析報表 | 可重現的亂數向量、邊界、取樣分布、上限質量與各自動兌現策略的RTP依據 |

現階段版本表為空，合法呼叫會得到 `ErrUnsupportedVersion`；即使只填版本表，`Generate` 仍回 `ErrMathNotImplemented`。不會偷偷回1倍、均勻亂數或舊樣本，避免把骨架當作已完成的機率。

`game/crash_math_test.go` 的 `TestScaffoldNeverReturnsFakeResult` 是目前未填狀態的保護測試；實作正式分布時，機率團隊應把它替換成正式版本的確定性測試。`test-only`、上限100及測試序列都是測試資料，不是建議正式設定。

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
# 機率尚未填寫時，下列例子應回錯誤，不能成功產出爆點：
go run ./examples/server -version not-installed
```

原始成對資料仍在 [../math/INTERFACE.md](../math/INTERFACE.md)、`../math/*.json`。本目錄 `examples/captured_end_rates.json` 僅擷取這些既有紀錄的單號／幣別／終點，用來核對型別及精度，**不能作正式亂數池或分布／RTP樣本**。

機率實作完成後，可用 `simulator.Run(g4104.GetCrashResult, input, N, target)` 檢查固定自動兌現策略。工具使用一單位本金、`target < EndRate`，回收包含本金，沒有計入實際錢包截位、費用、封頂或其他玩法；不自動啟動大量模擬，也不代替解析機率證明。
