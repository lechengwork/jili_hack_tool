# Gold Mine Express／淘金快車

平台 1842 → JILI 原始 gameID 644，入口 `/gme/`；已核對 THB 清單、新登入及驗章初始化。指定 THB try2/player001，禁止使用機率團隊保留的 tryplayer004brl。

已收 39 筆成功 SPIN，全部即時原子輸出到 `math/`；完整真正請求在 `request_math/`，機率入口為 `math/INTERFACE.md`、`math_644.proto` 與 `math_adapter.py`。每場獨立重推金鑰、重新驗章，完整請求與應用層回應 byte round-trip 通過，錯誤／衝突 0；見 `capture_validation_summary_20261204.json`。原廠 codec 為 `gme_644.proto`、`protocol_schema.json`（8個訊息，24組獨立比對），不套用其他遊戲盤面、倍率或 enum。未知 SDK 欄位與原始表示保留，未確認的下注／餘額語意不可拿來推導 RTP。

本機啟動：根目錄 `.venv/bin/python -B replay_644.py`；可加 `--source wire`、`--rounds <原始單號>`、`--no-browser`。預設 math，每次請求重新讀取；只接受已收的完整實際 request，沒有猜測下注或模式轉換。wire／math 各兩輪通過，共 156 次加密 SPIN 回應、2 個 request 池；暫存 math 盤面熱更新、無效值拒絕及客戶端隔離通過，未修改機率工作檔。只在重播時令 roundIndexV2 單調遞增，其他完整 payload 保持；未收過的 request 回 400，未知素材及非 crypto WASM 回 404。

專用 Chrome 使用假 SSO、只連本機 mock，不需要 VPN、sudo、系統 hosts 或 TLS 例外。859／644 使用 Chrome 程序內 DNS 將原 document hostname 映至 127.0.0.1，其他網域全部阻擋；保留原 main/game bytes。localhost SDK 相容副本固定來源 SHA、可逆、只在本地路徑／埠生效，原始 static 檔不改，未修改 Date。IAB 的859／644原始保護碼仍不相容，應使用專用 Chrome 入口。

已知 metadata 清單 2785 項全數存在，無缺少／無效或未解析 pack；真正 replay handler 驗證 3499 個檔案的 MIME 與完整 bytes，WebP 329/329 的檔頭、尺寸與 HTTP 通過。CCON／BINP 以本款原始 engine 隔離 decoder 比對，見 `ccon_metadata_validation.json`。補檔只用相同 UUID／版本／原始副檔名的來源，每個隨機檔獨立取得及記錄 SHA；沒有通用佔位內容。證據：`asset_validation.json`、`texture_validation.json`、`asset_snapshot.json`、`import_repairs.json`、`native_repairs.json`。清單檢查涵蓋鏡像 config 中的各 game／共用 bundles，不等同所有任意計算 URL 的動態可達性證明。

一鍵抓包 `./webcapture.sh 644`，每次新 URL、獨立 session／GRV／金鑰，最長900秒；每筆成功 SPIN 完整驗證後立即匯出。首場舊診斷程序的 BLOCKED 計數保留，實際 watcher／正式 finisher 收據為準。所有抓包、回放與測試由獨立 guardian 管理期限、記憶體、程序群組及精確快取收尾。私人 token、URL、GRV、金鑰和原始 sessions 被 git 忽略，公開檔另作實際憑證 bytes 排除檢查。

畫面證據見 `replay_browser_validation.json`：操作者已確認進場與可見 extra bet／特色或購買演出正常。有限樣本及已測可見模式不代表所有隨機演出、任意動態 URL、全語系、完整 SDK wallet／balance polling 語意或機率／RTP驗證；Windows 實機未驗收。`complete_acceptance_passed=false` 保留以上限制，不能把 metadata／HTTP 通過說成完整平台驗收。


首次在新 checkout 執行 adapter／replay 前，於專案根目錄執行 `npm ci --ignore-scripts` 安裝已鎖版的原始 codec harness 依賴；Python 環境需 requests、cryptography。本款不依賴其他遊戲的私人 runtime 或 node_modules。

### 2026-12-14 原站換版後的擷取更新

`./webcapture.sh 644` 現在每次新登入都會由當前 `/gme/` 入口解析並下載該次 application、settings、main config／JS 與 engine import map／入口，存於獨立 session。原站已從 main `13619`／Cocos 3.6 換成 main `21c8e`／Cocos 3.8.8；新版公版資源使用 `aeon/`、`astarte-aeon/`，擷取 fallback 已支援。沒有修改 Date 或略過版本核對，也沒有把舊 replay 的 static／SDK 改成新版。

新入口 `refresh_capture_assets.py` 已整合到一鍵流程，不必手動更新版本號。已消耗的 session 不可重新 refresh，應重新執行一鍵流程取得新 URL／金鑰。每次仍須先關 VPN 取 URL，再確認 Brazil／São Paulo 出口，使用獨立 Chrome。

新版原始 codec 與來源證據位於 `analysis/current/`。8 個訊息／41 個欄位與既有 schema 一致，24 組原始 codec／proto 比對及 39 筆既有完整 payload 的新版 codec 回歸通過。擷取、被動 watcher 與 finish 都會依當次來源 SHA256 選擇已驗證 codec；未驗證的新 main 或素材／schema 雜湊不符會停止 math，不會套用舊版證明。逐筆原始驗章、完整 payload byte round-trip、原子輸出與同單號修改保護保持啟用。

回歸：`.venv/bin/python -B games/644/test_capture_refresh.py`；原始 codec：`node --max-old-space-size=128 games/644/analysis/current/verify_codec.cjs`。本次是 capture 來源更新，既有 replay 仍使用已歸檔版本；不代表新版完整動態素材、所有演出或 Windows 實機驗收。真站擷取驗收摘要見下方；逐局驗收收據保留在本機。

本次真站 THB 驗收在本機新增 7 局（本機 math 共 46 局；這次程式更新不含新增逐局資料），全部在 SPIN 當下驗章及完整 payload round-trip 後即時寫入；收尾另從同場 GRV／公鑰重推金鑰，29 筆回應與 7 局完整請求／回應重驗通過，錯誤／衝突 0。`key.json` 現在以 0600 權限原子保存且拒絕不同金鑰覆寫；舊 session 缺少 sidecar 時 finish 仍可使用同場原始證據重推。7 項更新／來源拒絕／金鑰保存回歸通過。測試 Chrome 與 server 程序群組已確認清空，VPN 已恢復原本斷線狀態。
