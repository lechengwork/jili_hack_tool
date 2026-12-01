# MegaBlock 本機交付

2026-11-16 已完成使用者授權的官網免費 Demo 10 局，USD 0.12；四難度、5 win／5 lose、32 筆遊戲交換完整 byte round-trip。官網 game_mode `megablock`，不是 `megablock-empire`；官網清單 UUID、configuration gameId 與 CMS 平台 ID 分別保存，不混用。

機率入口：`math/INTERFACE.md`、`math/<原始單號>.json`、`math/schema.json`。雙向 adapter 為 `math_adapter.py`。每個多步局合併一個 JSON，spinReq 是輸入、data 是最新／最終結果，substeps 保留母局所有前置交換；輸出方式沿用 JILI，但依本款原生 JSON 與金額型別實作。

在 INOUT 根目錄啟動：

```sh
python3 replay.py
# http://127.0.0.1:9096/game?gameMode=megablock&operatorId=LOCALMOCK&authToken=LOCALMOCK&currency=USD&lang=en
python3 replay.py --source wire
python3 replay.py --rounds 476557c1-12c9-4329-944e-15e7f8286cb2
python3 replay.py --math-dir games/megablock/validation/modified_math
```

預設下注 0.12／EASY。按 Play 會開局並落下一層，之後依左上角下一步操作：payout 按 CASHOUT；step 才再按 Play。每局重讀 math、同難度循環；未抓的輸入／步驟拒絕。完全離線、只綁 loopback、模擬餘額，不發布外部網站。

`capture_validation.json` 是原始擷取彙整；`replay_validation.json` 是 adapter／後端回放／修改 math／熱載入／禁止覆蓋測試；`browser_validation.json` 與 validation/*.jpg 是實際前端驗證。動態素材與 Unity HTTP 編碼已核對，Windows 實機仍未驗證。

`demo_client.py` 使用新登入獨立 session，保存完整原包；`live_export.py` 每個成功 ACK 立即原子輸出 math，保護已修改檔；`finish_capture.py` 只重驗／補轉／彙整。新擷取必須明確呼叫 `capture.py --rounds N`，本次已完成 10 局，這些檢查與 replay 不會再跑官網遊戲。

```sh
python3 games/megablock/finish_capture.py
python3 games/megablock/verify_replay.py
python3 verify_assets.py
```

後端驗證需 Node.js（原生 JSON.parse 交叉解碼）與 requirements.txt 套件。sessions 有 token，只能留本機，不交付或版控；wire 不含登入資料。其他下注、bonus、autoplay、局中斷線、Windows 與正式平台驗證範圍見機率介面。10 局不能推導正式 RTP。
