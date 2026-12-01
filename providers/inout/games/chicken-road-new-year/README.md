# Chicken Road Ice

2026-11-16 已完成使用者明確授權的官網免費 Demo 10 局，USD 0.12，四種難度；8 win／2 lose，37 筆遊戲交換完整 byte round-trip。不是正式機率/RTP 推估。

機率入口：math/INTERFACE.md、math/<原始單號>.json、math/schema.json；雙向 adapter：math_adapter.py。沿用 JILI 的 spinReq/data／每局 JSON／子步驟／即時原子輸出格式，欄位與金額依本款實包。

在 INOUT 根目錄：

```sh
python3 replay.py --game chicken-road-new-year
# http://127.0.0.1:9121/game?gameMode=chicken-road-new-year&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en
python3 replay.py --game chicken-road-new-year --source wire
python3 replay.py --game chicken-road-new-year --math-dir games/chicken-road-new-year/validation/modified_math
python3 games/chicken-road-new-year/finish_capture.py
python3 games/chicken-road-new-year/verify_replay.py
python3 verify_road_assets.py --game chicken-road-new-year
```

先按 0.12，選 Easy，再按 Play。原版會開局並走第一步；依左上角下一步按 CASH OUT（withdraw）或 GO（step）。樣本按難度循環，未抓路徑明確拒絕。每局重讀 math，原始／修改回放均已驗證；修改副本顯示 0.39，餘額 1000.27。

原始資料在獨立 sessions/；登入憑證不交付或版控。wire/ 只保存遊戲應用層模板。live_export.py 每成功 ACK 立即匯出並保護機率修改；finish 只補轉與重驗。capture.py 必須明確傳 --rounds 才可能新增擷取，本次授權 10 局已用完；清單和 replay 都不會啟動官網遊戲。

驗證報告：capture_validation.json、replay_validation.json、runtime_asset_validation.json、browser_validation.json。早期初始化報告只作歷史準備證據，不能當作目前遊戲結果；最新局數以 capture_validation.json 為準。

只驗證 USD 0.12 與捕獲路徑；Windows、bonus／autoplay、局中斷線、其他外觀與正式平台尚未驗證，完整限制見機率介面。專案僅本機，不發布外部網站。
