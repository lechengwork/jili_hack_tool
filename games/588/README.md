# 3 Super Ace／3 超級王牌

平台 1843 → JILI 原始 gameID 588，入口 `/fullhouse9/`；已核對 THB 清單、新登入及驗章初始化。指定 THB try2/player001，禁止使用機率團隊保留的 tryplayer004brl。

## 2026-12-23 擷取更新至官方新版（main `5f98f`／game `327e3`／Cocos 3.8.8）

- 原因：官方換版後舊 `index.074e9.js` 已 404，原流程鎖定舊檔而在開 VPN／Chrome 前停止。現在每次登入由 `refresh_capture_assets.py` 解析當下入口，不混用舊檔。
- 格式：`customProto` 由 game bundle 搬到 main；7 個訊息、22 欄位與 `protocol_schema.json` 相同，math 格式不變。新版原廠 codec 證據在 `analysis/current/`，舊版在 `analysis/`；`capture_codec.py` 依該場來源 SHA 選用，未驗證的新版會在開瀏覽器前停止。
- 驗證：三場共 19 筆新版真實 SPIN（三個特色購買選項各 1 筆完整免費局、extra bet 1 筆），129 筆回應重新驗章、各場獨立重推金鑰及完整 byte round-trip 通過，錯誤／衝突 0，見 `capture_validation_20261223-*.json`。舊 30 局以新舊 codec 回歸通過。math 現有 49 筆。
- extra bet 判別（觀察，非官方語意）：請求帶 f26，且 f6 扣除贏分後每局減 9；一般局無 f26、減 3，新舊版一致。新版自然觸發的免費局尚未取樣。
- 操作：`./webcapture.sh 588`；每場是全新 Chrome profile，須由操作人員自行處理本機自簽憑證提示。首次載入約需一分鐘，期間黑畫面屬正常。
- 官方再換版時：`.venv/bin/python -B routex/oneclick_capture.py 588 --probe` 取得執行期字串，再用 `routex/decode_runtime_strings.cjs`、`routex/extract_codec_factory.cjs`（marker `AllPlate`）及 `analysis/current/` 的 extract／verify 腳本重建；內含的來源 SHA、helper 與 guard 名稱會隨版本改變，須依新來源重新確認。
- 本機 replay 已納入全部 49 局（前端仍是舊版 `074e9`，封包格式相同）。wire／math 各 49 局、8 個 request 池、98 筆加密回應通過；畫面實測見 `replay_browser_validation.json` 的 `revalidation_20261223`。
- replay 操作：只能重播已收過的下注與模式。一般局、extra bet 用押注 3；特色購買用押注 3（舊局）或 1（新局），購買視窗的押注要另外調。extra bet 打開開關後**直接按「确认」**，紅色「购买并使用」是切換鈕，再按會取消。免費局進場後要按一次轉動鍵才開始。畫面餘額取自各局原始值，跨場次會跳動。

以下為 2026-12-03／04 舊版紀錄：

已收 30 筆成功 SPIN，全部即時原子輸出到 `math/`；完整真正請求在 `request_math/`，機率入口為 `math/INTERFACE.md`、`math_588.proto` 與 `math_adapter.py`。每場獨立重推金鑰、重新驗章，完整請求與應用層回應 byte round-trip 通過，錯誤／衝突 0；見 `capture_validation_summary_20261203.json`。原廠 codec 為 `fullhouse9_588.proto`、`protocol_schema.json`（7個訊息，21組獨立比對），不套用其他遊戲盤面、倍率或 enum。未知 SDK 欄位與原始表示保留，未確認的下注／餘額語意不可拿來推導 RTP。

本機啟動：根目錄 `.venv/bin/python -B replay_588.py`；可加 `--source wire`、`--rounds <原始單號>`、`--no-browser`。預設 math，每次請求重新讀取；只接受已收的完整實際 request，沒有猜測下注或模式轉換。wire／math 各兩輪通過，共 120 次加密 SPIN 回應、5 個 request 池；暫存 math 盤面熱更新、無效值拒絕及客戶端隔離通過，未修改機率工作檔。只在重播時令 roundIndexV2 單調遞增，其他完整 payload 保持；未收過的 request 回 400，未知素材及非 crypto WASM 回 404。

專用 Chrome 使用假 SSO、只連本機 mock，不需要 VPN、sudo、系統 hosts 或 TLS 例外。859／644 使用 Chrome 程序內 DNS 將原 document hostname 映至 127.0.0.1，其他網域全部阻擋；保留原 main/game bytes。localhost SDK 相容副本固定來源 SHA、可逆、只在本地路徑／埠生效，原始 static 檔不改，未修改 Date。IAB 的859／644原始保護碼仍不相容，應使用專用 Chrome 入口。

已知 metadata 清單 2891 項全數存在，無缺少／無效或未解析 pack；真正 replay handler 驗證 3164 個檔案的 MIME 與完整 bytes，WebP 109/109 的檔頭、尺寸與 HTTP 通過。CCON／BINP 以本款原始 engine 隔離 decoder 比對，見 `ccon_metadata_validation.json`。補檔只用相同 UUID／版本／原始副檔名的來源，每個隨機檔獨立取得及記錄 SHA；沒有通用佔位內容。證據：`asset_validation.json`、`texture_validation.json`、`asset_snapshot.json`、`import_repairs.json`、`native_repairs.json`。清單檢查涵蓋鏡像 config 中的各 game／共用 bundles，不等同所有任意計算 URL 的動態可達性證明。

一鍵抓包 `./webcapture.sh 588`，每次新 URL、獨立 session／GRV／金鑰，最長900秒；每筆成功 SPIN 完整驗證後立即匯出。首場舊診斷程序的 BLOCKED 計數保留，實際 watcher／正式 finisher 收據為準。所有抓包、回放與測試由獨立 guardian 管理期限、記憶體、程序群組及精確快取收尾。私人 token、URL、GRV、金鑰和原始 sessions 被 git 忽略，公開檔另作實際憑證 bytes 排除檢查。

畫面證據見 `replay_browser_validation.json`：CUA 已確認一般局、三個特色選項各自完整的10／10／15免費局與結算返回，以及 extra bet 轉局；未見素材下載／關窗錯誤。有限樣本及已測可見模式不代表所有隨機演出、任意動態 URL、全語系、完整 SDK wallet／balance polling 語意或機率／RTP驗證；Windows 實機未驗收。`complete_acceptance_passed=false` 保留以上限制，不能把 metadata／HTTP 通過說成完整平台驗收。


首次在新 checkout 執行 adapter／replay 前，於專案根目錄執行 `npm ci --ignore-scripts` 安裝已鎖版的原始 codec harness 依賴；Python 環境需 requests、cryptography。本款不依賴其他遊戲的私人 runtime 或 node_modules。
