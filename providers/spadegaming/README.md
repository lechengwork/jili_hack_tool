# SpadeGaming 倉庫交付

目前僅收使用者指定的 `games/S-LK03/`：金刚传奇 极限路线／Legacy Of Kong Maxways。機率入口為該款 `math/INTERFACE.md`、`FIELD_GUIDE.md`、31份逐局 JSON、`math/schema.json` 與 `math_adapter.py`。

在倉庫根目錄：

```sh
python3 -m pip install -r providers/spadegaming/requirements.txt
python3 providers/spadegaming/replay.py
# http://127.0.0.1:9098/launch
```

預設PTS；THB用 `--currency THB`。原始結果用 `--source wire`；機率工作副本用 `--math-dir`。只回放已捕獲的輸入，沒有上游連線或隨機補結果。

`import_capture.py <HAR>` 是離線導入工具，原本擷取工具留在來源工作區 `/Users/dyson/Downloads/spadegaming/`。本倉庫未攜入私人HAR、原登入資料或伺服器session key；也沒有啟動舊版自動300局流程。原版 Go server 留在來源，新的本機 mock 依此款的實包與原始 codec 實作。

驗證：在本品牌目錄 `python3 -m unittest test_replay -v`；倉庫可用 `python3 check_provider_inventory.py --write-report` 統一檢查。
