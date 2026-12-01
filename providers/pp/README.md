# 倉庫 PP 交付入口

本品牌位於 `providers/pp/`，目前僅歸檔 `ar1limboplus`。從倉庫根目錄用 `python3 providers/pp/replay.py` 啟動，預設 http://127.0.0.1:9094/game。私人 sessions 未複製；使用根目錄 `check_provider_inventory.py` 執行可交付的離線驗證。原版完整 test_replay.py 部分測試需原私人 sessions。

# PP 遊戲清單

這是本機 PP 工作區，操作方式參考 Spadegaming：先看清單，由使用者指定單款後再開始擷取。

2026-11-16：已完成「瞬击行者+ / Limbo+」首款，10 局 math、5 筆入帳、本機 mock 和數值修改演出已驗證。操作入口與限制見 `games/ar1limboplus/README.md`，機率入口為 `games/ar1limboplus/math/INTERFACE.md`。

```sh
python3 replay.py
# http://127.0.0.1:9094/game，完全離線回放
```

## 開啟

需要 Python 3.9+，無額外套件。

```sh
cd /Users/dyson/Downloads/jili_hack_tool/providers/pp
python3 run_game.py
```

預設網址為 http://127.0.0.1:9091/ ，Ctrl+C 停止。Windows 可用 `py -3 run_game.py`。

```sh
python3 run_game.py --list
python3 run_game.py --list limbo
python3 run_game.py 129092943
python3 run_game.py --port 9092 --no-browser
```

頁面提供中英文名稱／平台 ID／PP 代碼搜尋、種類與平台啟用狀態篩選、分頁及指定文字複製。「選這款」只顯示資料，不登入、不抓包、不投注。沒有 capture API。

已抓取款項會讀取逐款驗證報告，顯示 math 局數及本機回放連結；需另行啟動 `replay.py`。清單 server 與 mock server 為不同本機程序。

## 資料來源與更新

2026-11-16 從 Joyfun CMS → 系統工具 → 遊戲管理 → 平台 PP → 查詢 → 下載，取得 749 筆，與 CMS 顯示總筆數一致。745 筆啟用、4 筆停用；包含 705 筆 SLOT、25 筆 CASINO_LIVE、12 筆 CASINO_VIDEO、7 筆 MINI_GAME。這是平台登錄清單，不代表 PP 官方全部遊戲，也不保證每款目前可登入。

- `games.json`：平台 ID（字串）、CMS game_no 對應的 PP code、中英文名稱、種類、啟用狀態。`runtime_verified=false` 表示尚未以實際登入回傳核對。
- `catalog_meta.json`：來源、匯入時間、原始 CSV SHA-256 與筆數。
- `sources/pp-cms-2026-11-16.csv`：此次 PP-only 原始匯出，沒有登入憑證。
- `import_catalog.py`：驗證平台、欄位、ID／code 唯一性後更新資料；拒絕混入其他平台。不改動未來的逐款抓包資料。

更新時在 CMS 重新篩選 PP 並下載，再執行：

```sh
python3 import_catalog.py "/path/to/game-list.csv"
```

截圖中的「瞬击行者+」已對照：平台 ID `129092943`，CMS PP code `ar1limboplus`，英文 `Limbo+`。尚未啟動驗證。

## 後續指定款的交付約定

指定後才建立 `games/<PP code>/`。預期素材放 `static/`、獨立抓包場次放 `sessions/`、逐筆成功結果即時輸出至 `math/`。機率介面、該款雙向 adapter、原始封包回放與 math 修改回放須依 PP 實包完成，這輪未實作。

每款須保留完整請求／回應、未知欄位、幣別及模式；以完整 payload 無損 round-trip 驗證，錯誤不得冒充成功樣本。免費局／連消保留子步驟與母局關係。math 原子寫入，禁止覆蓋機率團隊已修改檔案；finish 作補轉與驗證。登入憑證與 session key 不放進交付或版本控制。
