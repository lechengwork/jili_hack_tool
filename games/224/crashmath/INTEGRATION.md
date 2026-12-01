# Go Rush math／server 串接約定 v1

此約定使用已擷取的JILI224原始protobuf欄位，但新機率模組是我們要實作的結果產生器，不聲稱複製原廠分布。不同於逐局JSON回放，本介面只提供本局爆點；原有16份逐局JSON與adapter維持原樣。

## 最小函式介面

`g4104.GetCrashResult(*result.CrashInput) (*result.CrashOutput, error)`

| 欄位 | 型別／要求 | 負責方 |
| --- | --- | --- |
| `CrashInput.Version` | 明確且已安裝的版本ID，不從名稱推算RTP；未知版本回錯誤 | 工程選定、機率定義 |
| `CrashOutput.EndRate` | 有限float64，≥1且在該版本核定範圍內，保留完整精度 | 機率 |
| 版本最低／最高值 | 有限值、最低≥1、最高≥最低；須有取樣與截斷說明 | 機率 |
| 未實作／亂數故障／不合法結果 | 回error，out為nil，不開局、不補結果、不自動換版本 | 共同遵守 |

函式沒有玩家下注與幣別輸入，也不回傳 `TotalWin`／`Coin`／兌現紀錄。若新增特殊模式確實會影響分布，先擴充並版本化合約，不用隱藏全域狀態改結果。

亂數來源在每次呼叫中建立，機率取樣必須使用傳入 `randomNumber.Source`，讓測試可注入固定序列。`UnitFloat64`只提供53-bit的 `[0,1)` 轉換；0是合法輸入、1不會出現，公式須處理0及數值溢位。失敗不能改用時間種子或重抽掩蓋。

## 每局時序

1. Server建立精確round ID，選定版本並呼叫一次math。成功後將版本、raw EndRate與狀態持久保存，之後才開啟該局下注。當機／重連／重試讀同一結果，不重抽。
2. 已受理的所有玩家與雙下注區參考同一母局。鎖注、拒絕晚到下注、扣款、BetResp由server狀態機與交易控制；不能為某個人的自動兌現倍率另抽爆點。
3. Server決定單調遞增的 `R(t)`、起飛時點及推送節奏，讓這條曲線在爆點終止；原版前端使用 `SyncRate.rate/now` 演出。不需機率回傳動畫、時間戳或整條SyncRate序列。
4. 自動兌現依server確定的穿越時刻處理；手動兌現依server受理時刻及當局狀態處理。每個下注區至多結算一次。
5. 到達爆點時先關閉兌現狀態，發送 `FlyEnd`。已兌現者保留回收，尚未兌現者損失該區本金。歷史、排行榜和錢包由同一份真實server帳本產生。

如果後續保留投注前 `Info.serverHash`，必須另接真實的commit/reveal或核定公平性算法，並在開放下注前完成承諾。單純EndRate-only介面沒有提供種子鏈，不能用亂數hash或舊局seed宣稱新局可驗證。

## 倍率與相等邊界

**本專案v1採嚴格比較：有效兌現倍率 `x < raw EndRate`。`x == raw EndRate` 或大於都失敗；不加epsilon，不先把EndRate取到兩位。** 若產品要採其他政策，須先同步修改合約、機率分析與server驗收向量。

- `EndRate=1.00`：即爆；開始時的1倍不產生可兌現窗口。
- `EndRate=1.999`、auto=2.00：失敗，不能因畫面四捨五入成2.00而付款。
- `EndRate=2.00`、auto=2.00：失敗，符合v1相等政策；原廠實包尚未證明相等時的先後順序。
- `EndRate=2.001`、auto=2.00：應在到達2.00時成功，即使兩次SyncRate推送剛好跨過2.00與爆點，也不能因tick粗就漏付。用內部排程／事件時刻處理，不等待前端看到哪一格。
- 手動cashout不能依玩家傳來的倍率、客戶端時間或上一個畫面讀數直接支付；server必須判斷是否仍在有效窗口。
- 顯示倍率的兩位截位、實際可兌現倍率的量化、幣別最小單位與金額捨入由工程／產品定案並測試。先量化哪一個值不能各服務自行決定；全精度EndRate不因此改寫。
- 版本上限的質量／截斷策略由機率說明；不能超界後在server偷偷clamp。`FlyEnd.isMax`的true條件也須和核定封頂規則對齊；這裡不從欄位名稱推定原廠語意。

`simulator.Run`的理想化策略只計 `target × P(EndRate > target)`，含本金，尚未套任何費用、幣別捨入或派彩上限；不要把模擬值直接說成正式環境RTP。

## 原始封包分工

| 原始訊息／欄位 | 新系統來源 | 規則 |
| --- | --- | --- |
| `BetReq.betData[].bet / autoRate` | 玩家輸入、server驗證 | autoRate是目標，不是已兌現結果 |
| `BetReq.seed` | 客戶端／公平性流程 | EndRate-only模組不消費它；不可假稱保有原廠公平性算法 |
| `BetResp.roundIndex / betFailed` | server局號、受理狀態 | int64局號保持精度；JS／JSON跨層使用十進位字串 |
| `SyncRate.rate / now` | server的R(t)與時鐘 | 不得和爆點各自隨機生成，不提前送出未來EndRate |
| `CashOutReq.betType` | 玩家手動請求 | 原始下注區索引保留，與本局成功注單綁定 |
| `CashOut.myRate / win / betType / coin` | server兌現交易 | win包含該次回收本金；原子入帳、去重 |
| `FlyEnd.endRate` | 唯一的math raw EndRate | 終局前保密；終局傳完整精度 |
| `FlyEnd.totalWin` | 本帳號已兌現win加總 | 不是下注×爆點，也不是全場所有玩家的贏分 |
| `FlyEnd.coin / now / isMax` | server帳本／時鐘／核定上限政策 | 不從math範例或其他玩家帳本抄值 |
| `Info.serverHash`及公平性頁 | 真實核定的commit/reveal方案 | 隨機字串、固定值或舊局hash不能冒充新局驗證 |

原始schema：[../aviator_224.proto](../aviator_224.proto)；逐局捕獲schema：[../math_224.proto](../math_224.proto)。本合約不更改原始protobuf或刪除未知欄位。

## 畫面上哪些可以自己生成

| 類別 | 可以怎麼做 |
| --- | --- |
| 背景、粒子、裝飾、音效選擇 | 工程可獨立決定，不反過來改爆點／派彩 |
| 飛行時間、倍率曲線與更新節奏 | 工程設計，但曲線、手動／自動兌現與爆點使用同一時鐘／狀態機；不是互不相關的亂數 |
| mock假玩家、mock名單或示範紀錄 | 可以生成並清楚標成模擬資料；不可混入真實帳本／真實排行榜 |
| 真玩家下注、真兌現、餘額、歷史 | 依真實server事件計算；不能另抽或照搬其他局 |
| 公平性seed／hash | 必須對應真實算法與當局資料；EndRate-only第一階段不具備這項能力 |

## 既有 replay 的工程待接事項

目前 `../replay_server.py` 仍是「已錄倍率軌跡＋本機模擬下注／兌現」，沒有呼叫新math模組。機率完成後需另加產生器模式，使用同一個EndRate驅動曲線、兌現與FlyEnd；不能只覆寫最後封包的endRate。

本次唯讀檢查另確認：公開 `../replay_data/frames.jsonl` 沒有 `ts`，現行player卻直接讀事件 `ts`。接線時工程須補足可用時序來源／新的調度器；不能要求機率生成假「原始擷取時間」來掩蓋缺口。本次沒有更動既有replay或素材。

現有replay亦是每個連線自己的模擬cursor，不可當作已驗證的多人共局server。正式房間需要共享母局、重送去重、斷線恢復、競態測試與完整帳本。
