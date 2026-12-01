# 小廠遊戲交付清單

這份清單供機率團隊確認資料有無及開始修改逐局結果。JILI 仍在原有 `games/<JILI gameID>/`；INOUT、SPRIBE 分別在 `providers/inout/`、`providers/spribe/`。此次未搬 PP 或 SG，也未建立通用協定轉接層。

## 四款資料

| 品牌 | 遊戲／原碼 | 平台 ID | 完整局數 | 格式 | 逐局與欄位說明 | adapter | 抓包／匯出 | 重播 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| INOUT | MegaBlock / `megablock` | 待核對，不猜 ID | 10 | [JSON schema](providers/inout/games/megablock/math/schema.json)（原生 JSON，無 proto） | [math](providers/inout/games/megablock/math/)・[INTERFACE](providers/inout/games/megablock/math/INTERFACE.md)・[逐欄速查](providers/inout/games/megablock/math/FIELD_GUIDE.md) | [adapter](providers/inout/games/megablock/math_adapter.py) | [capture](providers/inout/games/megablock/capture.py) / [finish](providers/inout/games/megablock/finish_capture.py) | `python3 providers/inout/replay.py --game megablock` |
| INOUT | Chicken Road Ice / `chicken-road-new-year` | 待核對，不猜 ID | 10 | [JSON schema](providers/inout/games/chicken-road-new-year/math/schema.json)（原生 JSON，無 proto） | [math](providers/inout/games/chicken-road-new-year/math/)・[INTERFACE](providers/inout/games/chicken-road-new-year/math/INTERFACE.md)・[逐欄速查](providers/inout/games/chicken-road-new-year/math/FIELD_GUIDE.md) | [adapter](providers/inout/games/chicken-road-new-year/math_adapter.py) | [capture](providers/inout/games/chicken-road-new-year/capture.py) / [finish](providers/inout/games/chicken-road-new-year/finish_capture.py) | `python3 providers/inout/replay.py --game chicken-road-new-year` |
| INOUT | Chicken Road / `chicken-road` | 待核對，不猜 ID | 10 | [JSON schema](providers/inout/games/chicken-road/math/schema.json)（原生 JSON，無 proto） | [math](providers/inout/games/chicken-road/math/)・[INTERFACE](providers/inout/games/chicken-road/math/INTERFACE.md)・[逐欄速查](providers/inout/games/chicken-road/math/FIELD_GUIDE.md) | [adapter](providers/inout/games/chicken-road/math_adapter.py) | [capture](providers/inout/games/chicken-road/capture.py) / [finish](providers/inout/games/chicken-road/finish_capture.py) | `python3 providers/inout/replay.py --game chicken-road` |
| SPRIBE | Mines / `mines` | 118022005 | 45 | [math proto](providers/spribe/games/mines/math_mines.proto)＋SFS typed wire | [math](providers/spribe/games/mines/math/)・[INTERFACE](providers/spribe/games/mines/math/INTERFACE.md)・[逐欄速查](providers/spribe/games/mines/math/FIELD_GUIDE.md) | [adapter](providers/spribe/math_adapter.py) | [capture](providers/spribe/capture.py) / [finish](providers/spribe/export_math.py) | `python3 providers/spribe/replay.py` |

合計 75 局。清單中的抓包程式是工具有無的索引，不代表已授權新增擷取；此次未啟動官網遊戲。私人 sessions／token／玩家資料不複製，原始工作區保留。math、wire、素材、去識別初始化與既有驗證證據一併歸檔。INOUT 不使用 JILI proto；沒有 proto 不代表缺少 schema。

## 啟動與修改

從倉庫根目錄執行；首次在自己的 Python 環境安裝依賴：

```sh
python3 -m pip install -r providers/inout/requirements.txt -r providers/spribe/requirements.txt
python3 check_provider_inventory.py --write-report
```

各款的重播命令與 URL：

- **MegaBlock**：`python3 providers/inout/replay.py --game megablock`；[開啟本機遊戲](http://127.0.0.1:9096/game?gameMode=megablock&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en)。
- **Chicken Road Ice**：`python3 providers/inout/replay.py --game chicken-road-new-year`；[開啟本機遊戲](http://127.0.0.1:9121/game?gameMode=chicken-road-new-year&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en)。
- **Chicken Road**：`python3 providers/inout/replay.py --game chicken-road`；[開啟本機遊戲](http://127.0.0.1:9122/game?gameMode=chicken-road&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en)。
- **Mines**：`python3 providers/spribe/replay.py`；[開啟本機遊戲](http://127.0.0.1:9097/launch)。

依各款 INTERFACE 修改結果，保留必要型別、未知欄位與請求／子步驟順序；中途可領金額與終局回收需維持一致。可用各款 `--math-dir` 指定工作副本，`--source wire` 回放原始樣本。Mines 必須依左上角指引點選原始格子；未覆蓋輸入會拒絕。

## 這次歸檔核對

`provider_inventory_validation.json` 是此次從倉庫路徑重新執行的核對結果：完整局數、schema、math↔wire byte roundtrip、本機協定回放、修改 math／熱載入及已存素材的本機 HTTP。`provider_archive_manifest.json` 保存歸檔來源與逐檔 hash，供核對複製完整性。

本次沒有重做瀏覽器演出、全語系／完整動態依賴圖或 Windows 實機驗收。舊報告／截圖是 2026-11-16 的歷史驗證，不改日期冒充本次新測；成功複製與本機 HTTP 通過不等於所有可能素材已收齊。

## 已知範圍與限制

- **MegaBlock**：USD 0.12；4個難度有後端樣本，僅 EASY 有歷史圖形驗證；路徑倍率標示來自原始設定表；未全面驗證所有語系、動態資源、Windows、其他下注／bonus／斷線恢復。
- **Chicken Road Ice**：USD 0.12；4個難度有後端樣本，僅 EASY 有歷史圖形驗證；路徑倍率標示來自原始設定表；未全面驗證所有語系、動態資源、Windows、其他下注／bonus／斷線恢復。
- **Chicken Road**：USD 0.12；4個難度有後端樣本，僅 EASY 有歷史圖形驗證；路徑倍率標示來自原始設定表；未全面驗證所有語系、動態資源、Windows、其他下注／bonus／斷線恢復。
- **Mines**：IDR 4500／3顆地雷，39手動＋6 autoPlay；capture_round_id 是本機編號，不是原始伺服器單號；手動有歷史圖形驗證；autoPlay 僅協定回放驗證；未全面驗證所有語系、動態資源、Windows、其他下注／最高派彩／斷線恢復。

原版完整 `verify_replay.py`／`test_replay.py` 包含依賴私人 sessions 的擷取／匯出保護測試；倉庫用 `check_provider_inventory.py` 執行可交付部分，不需要原始來源資料夾。機率修改後的公平性 hash/history 只作原始證據，不代表修改結果仍通過原站公平性。
