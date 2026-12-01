# 倉庫位置補充（2026-12-01）

此品牌位於 `providers/spribe/`，以下 `games/` 均相對本品牌目錄。依使用者要求歸檔到共同倉庫，保留本品牌協定／schema；不套用 JILI ID、路由、加密或金額規則。原始私人 sessions 未複製；離線 math/wire/replay_data 為交付來源。新增抓包仍須使用者指定授權。倉庫驗證用根目錄 `check_provider_inventory.py`；舊驗證中依賴私人 sessions 的部分只供原工作區使用。

# SPRIBE 工作區

使用者指定平台118022005「地雷／mines」，要求沿用JILI抓包、逐回合math、雙向adapter與本機mock流程，並明確要求參考 `/Users/dyson/Downloads/fachai/` 的SmartFox實作。

- 所有逐款資料在 `games/mines/`；共用傳輸工具在根目錄。
- 以本款實包確認 schema，不能直接套 FaChai 的 EV_CS_SPIN、金額倍率或初始化內容。
- 每次登入獨立 session；原始 WS、登入token、玩家資料均在忽略版本控制的 sessions。
- 每筆成功遊戲交換通過完整 typed payload／frame round-trip 後立即更新 math；每回合含下注及所有開格／收款。complete=false不是完整已結算樣本。
- 不覆蓋機率已修改的JSON，原始版存在 session/math_original；衝突明確回報。
- 捕獲 ID 是本機生成的 capture_round_id，不能稱為原始伺服器單號。
- mock完全本機，不使用真站token，不轉送上游。手動／autoPlay與完整相關輸入分池，保持逐步路徑，拒絕未覆蓋的輸入。
- 本次工作已保存45回合，詳見README及各驗證報告。所有原檔保留、未知欄位保留；不得以猜測補造成功樣本。
