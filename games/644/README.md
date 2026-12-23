# Gold Mine Express／淘金快車

## 2026-12-23 擷取更新至 main `4dcb5`

官方再次換版。新版 codec 證據在 `analysis/4dcb5/`（8 個訊息、41 欄位，與 `protocol_schema.json` 相同，math 格式不變）；`analysis/current/` 保留給 21c8e replay 使用，不可覆蓋。既有 46 局以新舊 codec 回歸通過。真站新增 2 局一般局，22 筆回應重驗、金鑰獨立重推及完整 byte round-trip 通過，見 `capture_validation_20261223-155218-80ca4030.json`；math 共 48 筆，replay 仍為 46 筆。新版特色局未取樣。換電腦安裝見根目錄 `CAPTURE_SETUP.md`。

平台 **1842 → JILI 原始 gameID 644**，入口 `/gme/`。644 的 replay 原本已存在，但停留在 main `13619`；2026-12-14 僅更新了 capture。2026-12-17 已將預設 replay 更新為 **main `21c8e`／Cocos 3.8.8**，與已驗證的新版擷取來源一致。

在專案根目錄啟動：

```sh
npm ci --ignore-scripts
.venv/bin/python -B replay_644.py
```

Python 需 requests、cryptography；首次使用安裝已鎖版的原始 codec harness 依賴。預設 math，可加 `--source wire`、`--rounds <原始單號>`、`--math-dir <工作目錄>`、`--no-browser`。預設本地埠8645、最長900秒；專用 Chrome 僅將原 document hostname 映到本機，其他網域阻擋，不需真帳號、VPN、sudo、系統 hosts 或 TLS 例外。請使用此入口開啟專用 Chrome。

2026-12-17 操作者已重驗 **฿3 一般轉局**，以及 **底注฿1／40倍購買一次、10局免費遊戲完整播完並結算฿20.70**。購買來源單號 `2528512596000050644`，一般來源單號 `2528508420000100644`；回放單號為避免去重而單調遞增，來源單號另存。先前同版的一般請求池也已確認進場與轉局。見 `replay_browser_validation.json` 及 `analysis/shared-assets-20261217/mode_coverage.json`。目前介面未觀察到extra開關，且未收f26樣本；自然Bonus沒有樣本，不能把f23購買Bonus算成自然Bonus。多次購買、未觀察的稀有模式與Windows實機未驗收。

新版內嵌 transport WASM SHA256 為 `a37c84be893732e865f0c891f4f17aa8192bf8ff679a932b395b0d7c77771a06`，金鑰編碼由舊 XOR chunks 改為 xorshift64。`crypto_compat.py` 先驗完整來源 SHA，再只置換兩個32-byte公開測試金鑰陣列，實際63 bytes不同；原廠加密、驗章及函式程式碼保留，ABI與原生WASM編譯驗證通過。原始 main／game／static bytes保留；SDK只在本地供應來源雜湊固定、等長可逆的aeon-script相容副本，使檢查使用攔截前的原生描述符。未修改 Date 或全域 Function.prototype.toString。來源與結果見 `crypto_validation.json`、`sdk_validation.json`。

給機率的工作資料在 `math/`，完整真正請求在 `request_math/`，來源驗證在 `math_provenance/`；介面為 `math/INTERFACE.md`、`math_644.proto`、`math_schema.json` 與雙向 `math_adapter.py`。目前46筆THB：2026-12-04的39筆，加2026-12-14新版7筆。三場各自重推金鑰、174筆回應重新驗章、完整請求／應用層 payload byte round-trip 通過，未輸出 transport 憑證。機率工作檔未被測試覆蓋。

46局分為3個完整請求池；wire與math每池循環兩輪，各92次加密SPIN，共184次。另驗客戶端隔離、無效／未收請求拒絕、暫存math盤面熱更新及非法math拒絕。請求分池使用完整原始bytes，不猜下注倍率、模式enum或SDK財務欄位；只在回放時令roundIndexV2單調遞增。未收過的請求回400。wallet／balance polling仍保留原始回應，沒有宣稱完整財務模擬或RTP驗證。見 `replay_validation_math.json`、`replay_validation_wire.json`、`replay_sources.json`。

共用素材原先394個清單缺項已補齊：依644原始版本表、相同UUID／修訂與metadata，從已保存的原站公開快照補回2,089檔；逐檔核對來源SHA，不覆蓋任何既有不同內容。31份原始config共5,234個清單項全部存在，250個binary metadata已解析，缺項／未解析項為0；6,364個檔案經真正replay HTTP核對MIME與完整bytes，錯誤0。703/703 WebP及一個原metadata明列的PNG fallback均通過尺寸與HTTP檢查。該atlas格式為 `7@96_6@72_0_5@85`，沒有WebP；檢查器已改為驗證其真正PNG，不再由ASTC猜出不存在的WebP。

來源與修復證據為 `asset_repairs.json`、`asset_snapshot.json`、`asset_validation.json`、`texture_validation.json`。版本表還廣告一個未在已驗一般／購買模式觀察到的SDK standalone main `a616e`；其原站metadata仍404，另有一個原metadata列出的PNG備援原站未提供（同UUID的ASTC／WebP已驗證）；保留在 `asset_unresolved.json`，沒有替代檔或宣稱全域不可達。以上是已知清單與已觀察模式通過，仍不代表任意動態URL、全部SDK入口或Windows實機完整驗收。13619歷史及本次補檔前報告分別保存在 `analysis/replay-13619-before-21c8e/`、`analysis/shared-assets-20261217/before/`。

新版抓包仍用 `./webcapture.sh 644`。指定THB try2/player001，禁止使用機率團隊保留的tryplayer004brl。每次關VPN取得新的一次性URL，再確認Brazil／São Paulo VPN；使用獨立session／GRV／金鑰，不重用已消耗的登入。流程會解析當次application、settings、main與engine入口；未知來源SHA或schema不符即停止math。

每筆成功SPIN在驗章、原廠codec與完整request／response byte round-trip後立即原子輸出；已改過的同單號math不覆蓋，原始結果與衝突留在該場session。finish只重驗與收尾。已保存的新版真站7局全部完成上述檢查，錯誤／衝突0；本次12月17日做原包重驗與本地回放，沒有宣稱重新下真站注。新版codec證據在 `analysis/current/`：8訊息、41欄位、24組原始codec比對與39筆舊payload回歸通過。

驗證命令：

```sh
.venv/bin/python -B games/644/test_capture_refresh.py
.venv/bin/python -B games/644/test_crypto_compat.py
.venv/bin/python -B games/644/verify_replay.py
.venv/bin/python -B games/644/verify_assets.py
.venv/bin/python -B routex/test_texture_variants.py
```

長時間命令應透過 `routex/bounded_local.py` 設定期限、記憶體與程序群組清理。目前原先UUID清單與HTTP通過；另逐項盤點4,861個宣告圖片格式，4,860個存在，剩1個原站404的PNG備援，因此完整格式驗證仍回exit1，不能當全套素材通過。metadata明列且已存在的PNG fallback另列，不能拿來當成WebP。私人URL、GRV、金鑰、原始sessions及Chrome profiles不交付。這次沒有DEV／QA部署，也不替代DEV→QA及實體裝置驗收。
