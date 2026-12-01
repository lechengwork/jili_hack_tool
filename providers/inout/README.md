# 倉庫交付入口

本品牌已歸檔在 `providers/inout/`。先看倉庫根目錄 `PROVIDER_INVENTORY.md`；執行 `python3 check_provider_inventory.py` 可核對四款逐局資料與離線回放。此副本未包含私人 sessions、虛擬環境或憑證；請先安裝本目錄 requirements.txt。原先需要 sessions 的 capture/prepare/完整歷史測試，不能在交付副本直接執行。

# INOUT 本機工作區

來源：[INOUT 官網](https://inout.games/en/games)，共 83 款，不經 CMS。首款 MegaBlock（`megablock`）已完成官網免費 Demo 10 局、逐局 math、雙向 adapter、schema 與離線 mock；四難度樣本集中 `games/megablock/`。機率入口：`games/megablock/math/INTERFACE.md`。

```sh
python3 -m pip install -r requirements.txt
python3 run_game.py
# http://127.0.0.1:9095/，只看清單
python3 run_game.py --list
python3 import_catalog.py
python3 replay.py
# http://127.0.0.1:9096/game?gameMode=megablock&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en
```

清單選擇只顯示資料，不登入、不啟動、不抓其他遊戲。官網 UUID、game_mode、configuration gameId 與 CMS 平台 ID 分開保存；本款只驗證過官網免費 Demo，CMS platform_id 仍為 null。

回放頁預設 USD 0.12／EASY。按 Play 開局並落下一層，再依左上角下一步按 CASHOUT 或 Play。原始回放加 `--source wire`；修改演出範例加 `--math-dir games/megablock/validation/modified_math`。每局重讀 math、樣本循環，未捕獲路徑明確拒絕。詳見逐款 README。

工作流程參考 Spadegaming 官網入口，機率交付沿用 JILI spinReq/data、每局 JSON、即時原子寫入與完整 round-trip。協定、金額、模式與欄位依 MegaBlock 實包確認，不套他廠 schema。sessions 含憑證只留本機，不交付或版控。本機 mock 沒有上游 API，僅 127.0.0.1，不對外發布。

## Chicken Road Ice 與 Chicken Road

2026-11-16 已完成使用者明確授權的兩款各 10 局官網免費 Demo；每款 37 筆遊戲交換完整 byte round-trip、四種難度、逐局 math、雙向 adapter、schema 與離線 mock。原版前端的原始 math／wire 與修改派彩演出均驗證。機率入口分別在 games/chicken-road-new-year/math/INTERFACE.md 與 games/chicken-road/math/INTERFACE.md。

```sh
python3 replay.py --game chicken-road-new-year
# Ice: http://127.0.0.1:9121/game?gameMode=chicken-road-new-year&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en
python3 replay.py --game chicken-road
# Chicken Road: http://127.0.0.1:9122/game?gameMode=chicken-road&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en
```

選 0.12／Easy 再 Play，依左上角下一步按 CASH OUT 或 GO。`--source wire` 為原始封包，`--math-dir games/<code>/validation/modified_math` 示範修改後 0.39 派彩／1000.27 模擬餘額。每局重讀 math、分難度循環，未捕獲路徑明確拒絕。

新入口不連官網，不新增擷取；不加 --game 仍是既有 MegaBlock。Windows／正式平台、其他下注／外觀、bonus／autoplay 等未驗證範圍見各款介面。
