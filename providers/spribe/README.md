# 倉庫交付入口

本品牌已歸檔在 `providers/spribe/`。先看倉庫根目錄 `PROVIDER_INVENTORY.md`；執行 `python3 check_provider_inventory.py` 可核對四款逐局資料與離線回放。此副本未包含私人 sessions、虛擬環境或憑證；請先安裝本目錄 requirements.txt。原先需要 sessions 的 capture/prepare/完整歷史測試，不能在交付副本直接執行。

# SPRIBE 地雷抓包與離線 mock

已完成平台 `118022005` → SPRIBE `mines` 的登入與 SmartFox zone 核對。所有逐款產物位於 `games/mines/`。

## 已抓資料

2026-11-16：45 個完整回合，39 個手動回合、6 個 autoPlay 回合；手動回合中 8 個收款、31 個踩雷結束。來源是操作人員手動使用的 IDR 測試帳號，下注 4500、地雷 3 顆；autoPlay 包含原始選格輸入。所有 753 個 SFS frame 通過完整 payload 重建及原始完整 frame bytes 往返驗證。

## 開啟離線 mock

```sh
cd /Users/dyson/Downloads/jili_hack_tool/providers/spribe
python3 replay.py
# http://127.0.0.1:9097/launch
```

可指定局（這是本機捕獲序號，不是伺服器單號）：

```sh
python3 replay.py --rounds 20261116T102254+0800-0028
python3 replay.py --source wire
python3 replay.py --math-dir /absolute/path/to/math
```

頁面左上角有下一步指引，請依該局原始位置點擊。0028 的順序是：下注 4500／3 顆地雷 → 第 5 列第 2 欄 → 收款。列、欄從 1 開始。這是**樣本回放器**，不是任意開格的機率結果產生器；其他位置會拒絕，不會把原本安全格改套到任意位置。手動／autoPlay 依動作與完整相關輸入分池。

預設 math：每次新回合及每步結果送出前重讀。`--source wire` 用原始 typed frame 結果。mock 有獨立模擬餘額，不連真站、不需要 token／VPN，前端連線目標均為 loopback。原始 token／玩家資料已從離線 fixtures 去除。

## 給機率團隊

看 `games/mines/math/INTERFACE.md`、每回合 `math/<capture_round_id>.json`、`math_mines.proto`。完整雙向轉換在 `math_adapter.py`，傳輸 codec 在根目錄 `sfs_codec.py`。`wire/` 保留每步完整型別／順序模板與原始無憑證遊戲 frame，JSON 修改後由 adapter 重編。

## 再抓一場

已建立獨立 `.venv`，依賴為 aiohttp。現有 macOS 工具可直接執行：

```sh
python3 capture.py --config /absolute/path/to/private-config.json
# http://127.0.0.1:9096/launch
```

設定沿用 JILI 的 `login` 區段格式，`game_id` 固定指定 118022005。預設參考本機既有的專用測試帳號設定；設定與 token 不會複製進公開專案。每次新執行建立獨立 session；`--resume` 才會沿用最新 session。程式不自動下注、開格或收款。操作人員完成後 Ctrl+C 停止，再執行：

```sh
python3 export_math.py
```

現行 capture 內建逐步即時輸出；`export_math.py --watch` 可對已啟動的舊 capture 被動補匯出，不用中斷。finish 只重驗和彙整。已修改的機率檔案不覆蓋，原始版本留在私人 session/math_original。

## 與 FaChai 的共用與差異

參考 `/Users/dyson/Downloads/fachai/REVERSE_ENGINEERING.md`、`decode_ws2.py`、`fachai_server/types.go`、`ws.go`。共用 SFS2X frame、typed object／array、system handshake、login、heartbeat 與 extension message 包裝。以 FaChai 的 263 筆原始 frame 交叉驗證 codec，全數 byte round-trip 通過。

SPRIBE 的主遊戲指令是 `betHandler`、`openCellHandler`、`cashOutHandler`、`autoPlayHandler` 及各自回應；不套 FaChai 的 EV_CS_SPIN 或金額縮放。支援本次原始前端使用的壓縮標記及長 frame 長度。原始 SFS 型別、鍵順序、未知欄位全部保留；不認識的型別會報錯並保存 raw，不能產生假成功 math。

載入曾被本機代理 CSP 阻擋素材用的 blob worker，已修正為明確允許同源 blob worker。另以現代 OpenSSL 的獨立 Python 環境處理 SPRIBE config 站的 TLS；沒有停用憑證驗證。

## 驗證與限制

```sh
python3 -m unittest test_replay -v
```

涵蓋全部 frame／回合完整往返、math 與 wire 的手動／autoPlay 各兩次循環、派彩與餘額、逐步 math 熱載入、非法輸入拒絕、未知欄位、素材 SHA-256 及離線去識別檢查。前端已驗證進場、踩雷、收款，並用臨時 math 複本把 4960.22 改為 5000 後檢查可收款顯示與入帳。

目前只驗證這批 IDR／4500／3 顆地雷的桌機樣本；未驗證 Windows、mobile build、其他地雷數／下注額、免費投注、最高派彩及斷線恢復。樣本頻率不代表正式機率分布。詳見逐款驗證報告。
