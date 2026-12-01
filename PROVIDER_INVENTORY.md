# 多品牌遊戲交付清單

機率團隊可由下表確認逐局資料、schema／proto、adapter 及回放入口。JILI 保持原 `games/<gameID>/`，其他品牌在 `providers/<品牌>/games/<原碼>/`。

| 品牌 | 遊戲／原碼 | 平台 ID | 完整局數 | schema／proto | 機率入口 | adapter | 擷取／匯出 | 離線啟動 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| INOUT | MegaBlock / `megablock` | 待核對 | 10 | [JSON schema](providers/inout/games/megablock/math/schema.json) | [math](providers/inout/games/megablock/math/)・[INTERFACE](providers/inout/games/megablock/math/INTERFACE.md)・[欄位](providers/inout/games/megablock/math/FIELD_GUIDE.md) | [adapter](providers/inout/games/megablock/math_adapter.py) | [capture](providers/inout/games/megablock/capture.py) / [匯出](providers/inout/games/megablock/finish_capture.py) | `python3 providers/inout/replay.py --game megablock` |
| INOUT | Chicken Road Ice / `chicken-road-new-year` | 待核對 | 10 | [JSON schema](providers/inout/games/chicken-road-new-year/math/schema.json) | [math](providers/inout/games/chicken-road-new-year/math/)・[INTERFACE](providers/inout/games/chicken-road-new-year/math/INTERFACE.md)・[欄位](providers/inout/games/chicken-road-new-year/math/FIELD_GUIDE.md) | [adapter](providers/inout/games/chicken-road-new-year/math_adapter.py) | [capture](providers/inout/games/chicken-road-new-year/capture.py) / [匯出](providers/inout/games/chicken-road-new-year/finish_capture.py) | `python3 providers/inout/replay.py --game chicken-road-new-year` |
| INOUT | Chicken Road / `chicken-road` | 待核對 | 10 | [JSON schema](providers/inout/games/chicken-road/math/schema.json) | [math](providers/inout/games/chicken-road/math/)・[INTERFACE](providers/inout/games/chicken-road/math/INTERFACE.md)・[欄位](providers/inout/games/chicken-road/math/FIELD_GUIDE.md) | [adapter](providers/inout/games/chicken-road/math_adapter.py) | [capture](providers/inout/games/chicken-road/capture.py) / [匯出](providers/inout/games/chicken-road/finish_capture.py) | `python3 providers/inout/replay.py --game chicken-road` |
| SPRIBE | Mines / `mines` | 118022005 | 45 | [math proto](providers/spribe/games/mines/math_mines.proto) | [math](providers/spribe/games/mines/math/)・[INTERFACE](providers/spribe/games/mines/math/INTERFACE.md)・[欄位](providers/spribe/games/mines/math/FIELD_GUIDE.md) | [adapter](providers/spribe/math_adapter.py) | [capture](providers/spribe/capture.py) / [匯出](providers/spribe/export_math.py) | `python3 providers/spribe/replay.py` |
| PP | 瞬击行者+ / `ar1limboplus` | 129092943 | 10 | [math proto](providers/pp/games/ar1limboplus/math_ar1limboplus.proto) | [math](providers/pp/games/ar1limboplus/math/)・[INTERFACE](providers/pp/games/ar1limboplus/math/INTERFACE.md)・[欄位](providers/pp/games/ar1limboplus/math/FIELD_GUIDE.md) | [adapter](providers/pp/games/ar1limboplus/math_adapter.py) | [capture](providers/pp/capture.py) / [匯出](providers/pp/finish_capture.py) | `python3 providers/pp/replay.py` |
| SPADEGAMING | 金刚传奇 极限路线 / Legacy Of Kong Maxways / `S-LK03` | 待核對 | 31 | [JSON schema](providers/spadegaming/games/S-LK03/math/schema.json) | [math](providers/spadegaming/games/S-LK03/math/)・[INTERFACE](providers/spadegaming/games/S-LK03/math/INTERFACE.md)・[欄位](providers/spadegaming/games/S-LK03/math/FIELD_GUIDE.md) | [adapter](providers/spadegaming/games/S-LK03/math_adapter.py) | 舊擷取工具在來源工作區；倉庫僅離線導入 / [匯出](providers/spadegaming/import_capture.py) | `python3 providers/spadegaming/replay.py` |

合計 **6款、116個完整逐局檔**。SpadeGaming含27次一般SPIN與4次購買整包免費局，母局內保留連消與免費子局，不額外當成付費局加總；300筆只有結果的舊資料未計入完整樣本。INOUT／SG使用原生JSON schema，沒有proto不代表缺少介面。

## 啟動與修改

在倉庫根目錄，先在自己的 Python 環境安裝依賴：

```sh
python3 -m pip install -r providers/inout/requirements.txt -r providers/spribe/requirements.txt -r providers/pp/requirements.txt -r providers/spadegaming/requirements.txt
python3 check_provider_inventory.py --write-report
```

各款命令見上表；可加 `--source wire` 回放原始結果，或 `--math-dir` 指向機率工作副本。修改方式依各款INTERFACE，保留請求、型別、未知欄位及子步驟順序。

- **MegaBlock**：[本機入口](http://127.0.0.1:9096/game?gameMode=megablock&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en)；USD 0.12；4個難度有後端樣本，僅 EASY 有歷史圖形驗證；路徑倍率標示來自原始設定表；未全面驗證所有語系、動態資源、Windows、其他下注／bonus／斷線恢復。
- **Chicken Road Ice**：[本機入口](http://127.0.0.1:9121/game?gameMode=chicken-road-new-year&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en)；USD 0.12；4個難度有後端樣本，僅 EASY 有歷史圖形驗證；路徑倍率標示來自原始設定表；未全面驗證所有語系、動態資源、Windows、其他下注／bonus／斷線恢復。
- **Chicken Road**：[本機入口](http://127.0.0.1:9122/game?gameMode=chicken-road&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en)；USD 0.12；4個難度有後端樣本，僅 EASY 有歷史圖形驗證；路徑倍率標示來自原始設定表；未全面驗證所有語系、動態資源、Windows、其他下注／bonus／斷線恢復。
- **Mines**：[本機入口](http://127.0.0.1:9097/launch)；IDR 4500／3顆地雷，39手動＋6 autoPlay；capture_round_id 是本機編號，不是原始伺服器單號；手動有歷史圖形驗證；autoPlay 僅協定回放驗證；未全面驗證所有語系、動態資源、Windows、其他下注／最高派彩／斷線恢復。
- **瞬击行者+**：[本機入口](http://127.0.0.1:9094/game)；IDR c=2000、l=1、inp=200 的10局；dp_c 精確旗標／次數定義仍待確認；Windows／mobile／其他下注模式未驗證。
- **金刚传奇 极限路线 / Legacy Of Kong Maxways**：[本機入口](http://127.0.0.1:9098/launch)；27 SPIN＋4 BUY_FEATURE，PTS21／THB10 分開回放；300筆只有結果的舊樣本未列入完整回放數；727個明確素材依賴已補齊；完整動態圖與全語系 UI 尚未驗收；Windows／mobile／正式平台／斷線恢復／其他輸入未驗證。

## 驗證與資料保護

`provider_inventory_validation.json` 是從倉庫路徑執行的整合核對結果，區分局數、adapter/wire、循環、修改熱載入與素材範圍。各款 browser_validation／replay_validation 保留原驗證日期與限制。SpadeGaming另有本次原版前端的普通連消、修改派彩192及5次購買免費局結算驗證。

`provider_archive_manifest.json` 記錄原四款複製；`provider_archive_extension_manifest.json` 記錄這次PP原檔與SG新增交付／素材雜湊。私人sessions、登入憑證與HAR不交付，原工作區保留。既有機率修改不以原工作區重新覆蓋。此倉庫是本機樣本回放工具，不部署外部網站。

舊版完整測試部分依賴私人sessions，倉庫以 `check_provider_inventory.py` 執行可交付範圍；通過不代表未捕獲輸入、全語系圖形、完整動態依賴、Windows或正式平台已驗收。改過結果後，原始公平性／history只作來源證據。
