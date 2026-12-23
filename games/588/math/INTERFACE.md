# 3 Super Ace — 平台 1843／JILI 588

本款使用 THB／使用者指定的 try2/player001；BRL 的 tryplayer004brl 已保留給機率團隊，禁止自動登入。每次登入使用獨立 session 與金鑰，資料不跨幣別混用。

## 機率工作檔

- `math/<原始單號>.json`：完整成功 SPIN 應用層回應，單號以十進位字串保存。
- `../request_math/<原始單號>.json`：同筆實際送出的完整應用層請求。
- `../math_provenance/<原始單號>.json`：驗章、完整 byte round-trip、幣別及原始 codec 來源依據。
- `../math_588.proto`、`../math_schema.json`、`../math_adapter.py`：本款完整回應／請求的 schema 與雙向 adapter。
- `../fullhouse9_588.proto`、`../protocol_schema.json`、`../protocol_enums.json`：當前原廠 customProto 的七個 message 與原始 enum 數值。

每筆驗章成功的 SPIN 先通過原廠 AllPlate codec 與完整 payload byte round-trip，立即原子寫出 math。finish 只重驗及補轉。已有且內容不同的檔案會保留，原始結果與衝突紀錄留在私人 session，不能覆寫機率團隊的修改。

## 回應

`data` 對應原廠 `customProto.AllPlate`：`plate[]`、`win`、`bonusInfo`。每個 `Plate` 包含 `column[].row[]`、`combo[]`、`win`；Cell、Combo、AwardReel、BonusInfo 的所有已確認欄位均照原始 codec 保留，不把多盤面／連消／免費演出壓成一張盤面。

`roundIndexV2` 為本款原始單號。外層 `f2`、`f6` 及請求的 `f1`、`f25` 目前保留中性名稱，不套用其他遊戲的金額／倍率／enum 語意。所有 double 保留原值，不另乘除或四捨五入。

回應內的 `spinReq` 是伺服器副本，不保證等同實際請求：已觀察到它省略實際請求 f25 的內容。輸入研究應使用 `request_math/`，不能以回應副本替代。

## 保真與未知欄位

`_wire` 是原始應用層 bytes 的整數陣列 sidecar，用於保留欄位順序、明確出現的零值、未知欄位及原始表示；不含上層 token、共享金鑰或密文。改已命名欄位會改變重編碼結果，不能只改 `_wire` 冒充盤面修改。

`_unknown_fields` 明列尚未有完整 SDK schema 的欄位號、wire type 與原始值。這些欄位目前唯讀；保留並逐 byte 重編碼，禁止靜默丟棄或猜測語意。已觀察到回應 f3，以及部分實際請求的 f23、f26；不能直接套用別款的購買或額外下注定義。

JSON 的 bytes 欄位採 0–255 整數陣列，是此 adapter 的表示；使用標準 protojson 時需處理其 bytes/base64 表示差異。

Python 入口：`wire_to_math(payload)`、`math_to_wire(value)`、`request_to_math(payload)`。每次 wire_to_math 會以本款當前原廠 AllPlate codec 獨立核對；不支援或未能保真的封包保留 raw 並記錄錯誤，不輸出看似成功的 math。

## 擷取及重驗

專案根目錄執行 `./webcapture.sh 588`，自動關 VPN／確認 TW、取得新 URL、準備獨立來源、連 São Paulo／確認出口並開專用 Chrome。由操作人員進場及轉局；不開 DevTools。每場最長 900 秒，到期會停止服務並關閉該場專用 Chrome；續抓須新登入，不沿用舊 URL／金鑰。

重驗：`.venv/bin/python -B games/588/finish_capture.py --session <該場絕對路徑>`。收據含重新推導金鑰、驗章及完整請求／回應 round-trip 結果；不是首次輸出 math 的必要步驟。

## 驗證範圍

2026-12-03 三場共 30 個成功單號、155 筆回應重新驗章，並各自獨立重推 session key；完整請求／回應 byte round-trip、math 轉換與衝突檢查通過。使用者確認操作三種特色遊戲與 extra bet；原廠 BonusType 數字組合與多 Plate 保留。總數看 capture_validation_summary_20261203.json，各場看 capture_validation_<session>.json；不以有限樣本推論全模式、機率分布或 RTP。

已知 config／metadata 素材清單的 2,891 項均存在；3,164 個鏡像檔與 109 個 WebP 通過真正 replay HTTP 的 MIME／完整 bytes，521 個 CCON 容器與原始 engine decoder 比對通過。詳見 asset_validation.json、texture_validation.json、ccon_metadata_validation.json。computed/dynamic bundle 路徑仍需逐一確認，不能宣稱所有動態依賴或 Windows 驗收完成。

離線加密回放：wire 與 math 各測 30 局／每池兩輪，共 120 筆回應通過；僅本地 roundIndexV2 做單調遞增，其餘 payload 不變。暫存副本 Cell.symbol 修改可熱載入，無效 math 拒絕送出。五個 pool 只按完整實際 request bytes 分組，不替未知 SDK 欄位推論模式／金額。

本機入口：專案根目錄 `.venv/bin/python -B replay_588.py`，預設 math，可加 `--source wire`、`--no-browser`、`--rounds <單號>`。僅 127.0.0.1、假 SSO、無上游；每場最長 900 秒，關閉專用視窗後回收 server／Chrome 程序群組與可重建快取。餘額保留來源應用層 bytes，尚未確認 SDK wallet／balance polling 語意，不能聲稱餘額模型或瀏覽器演出已驗收。

瀏覽器控制目前逾時，尚未取得可驗證的畫面或連續演出；Windows 實機仍待驗收。首場在 14:20:03 因 900 秒上限收尾，最後演出是否完整播畢未獨立確認。


## 2026-12-04 擷取與回放狀態

30 筆 THB math 已完成獨立金鑰重推、驗章及完整請求／應用層 byte round-trip。來源與回放命令見本款 README；math 每次請求熱讀，未知欄位保持唯讀。已知素材清單及全部 3164 個鏡像檔通過真正 replay HTTP，WebP 109/109。原始及即時工作檔未被驗收測試修改。Windows、任意動態 URL 及完整 SDK 財務語意仍未驗收，最新驗收範圍以本節、README 與正式報告為準。

## 2026-12-23 新版擷取

官方新版（main `5f98f`）封包格式與本文件相同，欄位不變；新增 19 筆（三個特色購買選項各 1 筆、extra bet 1 筆，其餘一般局），math 共 49 筆。新版自然觸發免費局尚未取樣。

replay 已納入全部 49 筆：wire／math 各 8 個 request 池、98 筆加密回應通過，取代上文 30 局／5 池的舊數字；瀏覽器畫面也已實測（取代上文「瀏覽器控制逾時」），範圍與操作方式見 README 2026-12-23 節。前端仍為舊版，Windows 未驗。
