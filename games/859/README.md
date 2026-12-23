# Fortune Garuda 500 JACKPOT／迦羅戰神 500 JACKPOT

## 2026-12-23 擷取更新至 main `aa5fe`（Cocos 3.8.8）

原流程綁定舊檔 `60c60`，官方換版後會停止。現在每次登入由 `refresh_capture_assets.py` 解析當下入口，`capture_codec.py` 依來源 SHA 選用已驗證的 codec（新版 `analysis/current/`，舊版 `analysis/`），未驗證版本在開 VPN 前停止。6 個訊息、44 欄位與 `protocol_schema.json` 相同，math 格式不變；既有 73 局以新舊 codec 回歸通過。真站新增 1 局一般局，28 筆回應重驗通過，見 `capture_validation_20261223-155433-31b3b4cf.json`；math 共 74 筆，replay 仍為 73 筆。新版特色局未取樣。換電腦安裝見根目錄 `CAPTURE_SETUP.md`。

平台 1841 → JILI 原始 gameID 859，入口 `/fg5jp/`；已核對 THB 清單、新登入及驗章初始化。指定 THB try2/player001，禁止使用機率團隊保留的 tryplayer004brl。

已收 73 筆成功 SPIN，全部即時原子輸出到 `math/`；完整真正請求在 `request_math/`，機率入口為 `math/INTERFACE.md`、`math_859.proto` 與 `math_adapter.py`。每場獨立重推金鑰、重新驗章，完整請求與應用層回應 byte round-trip 通過，錯誤／衝突 0；見 `capture_validation_summary_20261204.json`。原廠 codec 為 `fg5jp_859.proto`、`protocol_schema.json`（6個訊息，18組獨立比對），不套用其他遊戲盤面、倍率或 enum。未知 SDK 欄位與原始表示保留，未確認的下注／餘額語意不可拿來推導 RTP。

本機啟動：根目錄 `.venv/bin/python -B replay_859.py`；可加 `--source wire`、`--rounds <原始單號>`、`--no-browser`。預設 math，每次請求重新讀取；只接受已收的完整實際 request，沒有猜測下注或模式轉換。wire／math 各兩輪通過，共 292 次加密 SPIN 回應、3 個 request 池；暫存 math 盤面熱更新、無效值拒絕及客戶端隔離通過，未修改機率工作檔。只在重播時令 roundIndexV2 單調遞增，其他完整 payload 保持；未收過的 request 回 400，未知素材及非 crypto WASM 回 404。

專用 Chrome 使用假 SSO、只連本機 mock，不需要 VPN、sudo、系統 hosts 或 TLS 例外。859／644 使用 Chrome 程序內 DNS 將原 document hostname 映至 127.0.0.1，其他網域全部阻擋；保留原 main/game bytes。localhost SDK 相容副本固定來源 SHA、可逆、只在本地路徑／埠生效，原始 static 檔不改，未修改 Date。IAB 的859／644原始保護碼仍不相容，應使用專用 Chrome 入口。

已知 metadata 清單 2675 項全數存在，無缺少／無效或未解析 pack；真正 replay handler 驗證 3174 個檔案的 MIME 與完整 bytes，WebP 219/219 的檔頭、尺寸與 HTTP 通過。CCON／BINP 以本款原始 engine 隔離 decoder 比對，見 `ccon_metadata_validation.json`。補檔只用相同 UUID／版本／原始副檔名的來源，每個隨機檔獨立取得及記錄 SHA；沒有通用佔位內容。證據：`asset_validation.json`、`texture_validation.json`、`asset_snapshot.json`、`import_repairs.json`、`native_repairs.json`。清單檢查涵蓋鏡像 config 中的各 game／共用 bundles，不等同所有任意計算 URL 的動態可達性證明。

一鍵抓包 `./webcapture.sh 859`，每次新 URL、獨立 session／GRV／金鑰，最長900秒；每筆成功 SPIN 完整驗證後立即匯出。首場舊診斷程序的 BLOCKED 計數保留，實際 watcher／正式 finisher 收據為準。所有抓包、回放與測試由獨立 guardian 管理期限、記憶體、程序群組及精確快取收尾。私人 token、URL、GRV、金鑰和原始 sessions 被 git 忽略，公開檔另作實際憑證 bytes 排除檢查。

畫面證據見 `replay_browser_validation.json`：操作者已確認看到轉軸並能正常轉局。有限樣本及已測可見模式不代表所有隨機演出、任意動態 URL、全語系、完整 SDK wallet／balance polling 語意或機率／RTP驗證；Windows 實機未驗收。`complete_acceptance_passed=false` 保留以上限制，不能把 metadata／HTTP 通過說成完整平台驗收。


首次在新 checkout 執行 adapter／replay 前，於專案根目錄執行 `npm ci --ignore-scripts` 安裝已鎖版的原始 codec harness 依賴；Python 環境需 requests、cryptography。本款不依賴其他遊戲的私人 runtime 或 node_modules。
