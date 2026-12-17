# Gold Mine Express／淘金快車

平台 **1842 → JILI 原始 gameID 644**，入口 `/gme/`。644 的 replay 原本已存在，但停留在 main `13619`；2026-12-14 僅更新了 capture。2026-12-17 已將預設 replay 更新為 **main `21c8e`／Cocos 3.8.8**，與已驗證的新版擷取來源一致。

在專案根目錄啟動：

```sh
npm ci --ignore-scripts
.venv/bin/python -B replay_644.py
```

Python 需 requests、cryptography；首次使用安裝已鎖版的原始 codec harness 依賴。預設 math，可加 `--source wire`、`--rounds <原始單號>`、`--math-dir <工作目錄>`、`--no-browser`。預設本地埠8645、最長900秒；專用 Chrome 僅將原 document hostname 映到本機，其他網域阻擋，不需真帳號、VPN、sudo、系統 hosts 或 TLS 例外。請使用此入口開啟專用 Chrome。

2026-12-17 操作者已確認**進場並正常轉完一局**，對應來源單號 `2542404275000010644`；操作要求為底注3,000、extra OFF。這是當前版本的一般試轉確認；其他模式、完整特殊演出、任意動態 URL、全語系及 Windows 實機未在本次重驗。不能沿用13619的畫面確認冒充21c8e全模式通過。詳見 `replay_browser_validation.json`。

新版內嵌 transport WASM SHA256 為 `a37c84be893732e865f0c891f4f17aa8192bf8ff679a932b395b0d7c77771a06`，金鑰編碼由舊 XOR chunks 改為 xorshift64。`crypto_compat.py` 先驗完整來源 SHA，再只置換兩個32-byte公開測試金鑰陣列，實際63 bytes不同；原廠加密、驗章及函式程式碼保留，ABI與原生WASM編譯驗證通過。原始 main／game／static bytes保留；SDK只在本地供應來源雜湊固定、等長可逆的aeon-script相容副本，使檢查使用攔截前的原生描述符。未修改 Date 或全域 Function.prototype.toString。來源與結果見 `crypto_validation.json`、`sdk_validation.json`。

給機率的工作資料在 `math/`，完整真正請求在 `request_math/`，來源驗證在 `math_provenance/`；介面為 `math/INTERFACE.md`、`math_644.proto`、`math_schema.json` 與雙向 `math_adapter.py`。目前46筆THB：2026-12-04的39筆，加2026-12-14新版7筆。三場各自重推金鑰、174筆回應重新驗章、完整請求／應用層 payload byte round-trip 通過，未輸出 transport 憑證。機率工作檔未被測試覆蓋。

46局分為3個完整請求池；wire與math每池循環兩輪，各92次加密SPIN，共184次。另驗客戶端隔離、無效／未收請求拒絕、暫存math盤面熱更新及非法math拒絕。請求分池使用完整原始bytes，不猜下注倍率、模式enum或SDK財務欄位；只在回放時令roundIndexV2單調遞增。未收過的請求回400。wallet／balance polling仍保留原始回應，沒有宣稱完整財務模擬或RTP驗證。見 `replay_validation_math.json`、`replay_validation_wire.json`、`replay_sources.json`。

素材已切到 aeon／astarte-aeon 3.8；4,275個現有檔案經真正replay HTTP核對MIME與完整bytes，錯誤0；WebP513/513檔頭、尺寸及HTTP通過。GME四個bundle的已知清單無缺檔。**共用bundle盤點仍有394個缺項、390個未覆蓋項**，含原站404的4個import packs及因此無法還原的native副檔名，不能宣稱完整素材驗收。未使用空白檔、改副檔名或任意404成功回應。來源逐檔SHA與缺口見 `asset_snapshot.json`、`asset_validation.json`、`texture_validation.json` 及 `analysis/replay-refresh-21c8e/`；13619的歷史報告保留在 `analysis/replay-13619-before-21c8e/`。

新版抓包仍用 `./webcapture.sh 644`。指定THB try2/player001，禁止使用機率團隊保留的tryplayer004brl。每次關VPN取得新的一次性URL，再確認Brazil／São Paulo VPN；使用獨立session／GRV／金鑰，不重用已消耗的登入。流程會解析當次application、settings、main與engine入口；未知來源SHA或schema不符即停止math。

每筆成功SPIN在驗章、原廠codec與完整request／response byte round-trip後立即原子輸出；已改過的同單號math不覆蓋，原始結果與衝突留在該場session。finish只重驗與收尾。已保存的新版真站7局全部完成上述檢查，錯誤／衝突0；本次12月17日做原包重驗與本地回放，沒有宣稱重新下真站注。新版codec證據在 `analysis/current/`：8訊息、41欄位、24組原始codec比對與39筆舊payload回歸通過。

驗證命令：

```sh
.venv/bin/python -B games/644/test_capture_refresh.py
.venv/bin/python -B games/644/test_crypto_compat.py
.venv/bin/python -B games/644/verify_replay.py
.venv/bin/python -B games/644/verify_assets.py
```

長時間命令應透過 `routex/bounded_local.py` 設定期限、記憶體與程序群組清理。素材檢查目前因上述缺口回exit1，須讀報告；不能當全套通過。私人URL、GRV、金鑰、原始sessions及Chrome profiles不交付。這次沒有DEV／QA部署，也不替代DEV→QA及實體裝置驗收。
