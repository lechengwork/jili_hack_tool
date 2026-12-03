# 2026-12-03 後續：BuyFeature 50×／100×各30筆已補齊

本次指定60個新購買回合清單見 `buyfeature_batch_20261203.json`；給機率AI的讀取入口見 `BUYFEATURE_SAMPLES_20261203.md`，驗收收據見 `buyfeature_validation_20261203.json`。每筆配對 math、request_math 與 math_provenance。BRL與歷史IDR分開，不混入舊IDR replay；pull後不需套舊patch。下方15局是上午較早的驗收快照。

# 2026-12-03：BRL／TADA 新場次收包已驗收

這是實際 UAT 新登入與新轉局，並非本地 replay。測試玩家 `tryplayer004brl`、代理 `zh1`、幣別 BRL；來源表為 account_registry.json 指向的 JF 表 JFS-BRL 列。測試點數已由使用者手動加值；本輪由使用者操作轉局及購買。

實測 15 局：一般 10、extra bet 3、50倍／100倍內購各 1。69 筆回應重新驗章／解密通過，15 局在 finish 前已即時寫出 math；原始請求、完整回應及本次原始 rcProto2 均完成 byte round-trip，錯誤 0。兩筆購買均演出結束，末段剩餘次數為 0。去憑證收據為 `capture_validation_20261203.json`。

## 給接收方本地 AI 的設定與操作

程式差異檔為 `capture_tools_20261203.patch`，只包含相關程式、說明與無憑證範例，不含私人設定、sessions、金鑰或本次 math 資料。v2 結構可能不同，先讓 AI 核對路徑及既有改動再移植，不能未審閱就強制套用。

1. 複製 `capture_config.brl.example.json` 為同目錄的 `capture_config.brl.local.json`，從來源表取 JFS-BRL 的現有 Token 填入私有設定。不要改根目錄共用 config.json，也不要把 Token、SSO URL、key、GRV 或 webcap 內容交付或提交版本庫。這個範例的完整 game_id 為 `111000573`，不是平台編號 1837。
2. 本次實際路由：document `uat-wbgame.tadagaming.com/rc2/`、be `uat-wbwebapi.tadagaming.com`、gs `uat-wbslot-fd.tadagaming.com`、platform `uat-platform.tadagaming.com`。`capture_profile.py` 逐項核對 LoginGame 原樣回傳值，未知路由拒絕；不能沿用舊 JILI/IDR 的固定 host。
3. 每次新登入建立獨立 webcap session、素材目錄及金鑰。新前端從該次 document origin 的入口、版本表與 config 取得；本次實際為 SDK `0e5f5`、other `8f015`、tadaMain `f95a7`。**真站收包沒有套用下方的封存 replay 日期補丁**，而是使用當前原站版本。每次準備會抽出該版原始 codec，逐欄比對 573 schema；不符就保留來源、阻止 math。
4. 必須先關 VPN／確認台灣出口，取得全新 URL，再準備素材與 server，最後連 São Paulo／確認成功，立刻開專用視窗。不要反覆使用舊 URL。前兩輪延遲後停在 MSG103；第三輪待命視窗快速啟動，在取 URL 約 62 秒後成功 SSO。這支持縮短等待，但不是量測出的固定 Token 有效期限，也沒有證明所有 MSG103 都是過期。

macOS 本機已驗收的指令（都在專案根目錄）：

```sh
# 操作人員先開此待命程式；會等待下一次新登入與 vpn_ready，不會立即開頁。
.venv/bin/python -B games/573/open_capture.py --wait-for-new-login
```

另一個受管理的終端／AI 工作：

```sh
# 確認 VPN 關閉後
LOGIN_RETRIES=1 .venv/bin/python -B games/573/login_capture.py
.venv/bin/python -B games/573/refresh_capture_assets.py
# 若已留有相同 TADA 版本的前次 session，可在上一條加 --reuse-session <session絕對路徑>
# 工具仍會重新取得入口／版本／遊戲 config 及 codec，逐項驗來源與 SHA，絕不重用登入金鑰。
.venv/bin/python -B games/573/run_capture_server.py
```

確認 São Paulo 已連線後，在本次 session 建立 `vpn_ready`，待命程式才會自動開啟新 URL。沒有使用待命程式時，可在確認 VPN 後直接執行 `open_capture.py`，但應盡快開啟。所有程式都以這次 `login_session.local.json` 指向的 session 為準，不能混用 `current_session.txt` 或舊金鑰。建立 marker 的等效 Python：

```python
import json
from pathlib import Path
launch = json.loads(Path('games/573/login_session.local.json').read_text())
Path(launch['capture_session'], 'vpn_ready').touch()  # 僅在已實際確認 São Paulo 後
```

進場後由操作人員轉局。觀察 `webcap/<session>/capture_status.json`：actual_currency 必須為 BRL、verified_success_spins 與 published 應同步增加、errors 應為 0。每局立即產生 `math/<單號>.json`，新程式另寫 `request_math/<單號>.json` 與 `math_provenance/<單號>.json`。已被機率修改的同單號檔不覆寫，衝突與原始結果留在 session。結束時關專用 Chrome，在該 session 建立 stop 或停止 bounded server，再執行：

```sh
.venv/bin/python -B games/573/finish_capture.py
```

finish 只重驗／補轉，不是首次輸出 math 的必要步驟。本機代理憑證檢查仍開啟；任何安全提示須由操作人員自行核對處理，不能加入 ignore-certificate-errors。server 預設 900 秒、512MiB 監控；Chrome 另有 900 秒及 2560MiB 群組監控，逾時會收尾，續抓須新登入。

## v2／Windows 移植邊界

對方的 jili_hack_tool_v2 不在本機，不能宣稱已直接修改或在其 Windows 驗收。請其 AI 沿用 v2 的本機代理及瀏覽器生命週期工具，移植本款 `capture_profile.py`、新登入／前端刷新、`capture_server.py`、`capture_network.js`、即時 exporter、request adapter 及 finish 的驗證邏輯。`open_capture.py` 的 Chrome 路徑／ps／程序群組與 `run_capture_server.py` 的 Darwin libproc 必須換成該系統的等效受限機制，不能原樣貼到 Windows。

前端分析使用 `analysis/decode_strings.cjs`、`extract_codec.cjs`、`verify_current_codec.cjs`、`check_current_payloads.cjs`，需要專案現有 acorn 與 protobufjs/minimal。此處 protobufjs 只是共用 runtime，不使用 545 的遊戲 schema。若 v2 模組位置不同，調整 require 路徑，仍用 573 的原始 codec 與 schema。

新舊幣別來源見 math/INTERFACE.md；BRL 新局不會自動加入歷史 IDR replay。這次驗收的是 macOS Chrome 新場次收包，不代表 Windows 或當前 TADA 全素材依賴圖已驗收。

---

# 幸運金幣2 — JILI 573／需求平台標籤 1837

2026-11-06 在 Joyfun CMS 以「幸运金币2」精確查詢，唯一結果為 `111000573`；新 LoginGame 回傳 `/rc2/?gameID=573`。證據見 mapping.json。平台標籤 1837 來自本次需求，不能把其他同名 ID 714 視為本款。

所有程式、素材與擷取都在本目錄。原始 codec 為本款 `rc2/assets/main/index.ade01.js` 的 `rcProto2`，不是 545 或 696 的盤面 schema。分析工具只共用第三方 protobufjs runtime，不載入其他遊戲 schema。

## 擷取

1. 關 VPN，確認 Taiwan 出口，執行 `.venv/bin/python -B games/573/login_capture.py`，取得新的一次性 URL。
2. 執行 `.venv/bin/python -B -u games/573/capture_server.py`。新登入建立獨立 webcap/session，不恢復其他登入的 key。
3. 連 Brazil／São Paulo 並確認出口，再執行 `.venv/bin/python -B games/573/open_capture.py`。
4. 操作人員轉局。每筆成功 SPIN 即時解密、驗章，經原始 rcProto2 codec 與完整 payload byte round-trip，寫入 session/math 及 math/單號.json。不要開 DevTools。
5. `.venv/bin/python -B games/573/finish_capture.py` 只重驗完整行、補轉與彙整，不是第一次產生 math 的必要步驟。

本機服務只聽 127.0.0.1:8573，不改 hosts；Chrome 保留憑證驗證。只關本 session 記錄的 server.pid／chrome.pid，不中斷其他遊戲。素材首次載入會逐項從原 CDN 補齊，可能在 99% 停留，應先查 capture.log。

初次執行的 collector 已內建即時輸出；watch_math.py 補上原子不覆寫發布及重驗，無須中斷視窗。後續啟動已直接使用相同的專用 exporter。

## 帳號與隱私

本次沿用本專案已保留的擷取帳號 tryplayer003idr／IDR。登入工具讀既有 private config 的憑證，不修改共用 config.json；每款的新登入 URL、GRV、key、封包與 profile 各自保存在其 session。初始化實包 f1 已觀察到 IDR 幣別，不能混算幣別或 RTP。原始資料與憑證均排除版本控制。

## 驗證現況

187 局成功 SPIN 已通過簽章、原始 rcProto2、完整請求／回應 byte round-trip。涵蓋一般 109 局、extra bet 76 局、50 倍內購 1 局、100 倍內購 1 局。來源與限制見 coverage.json。

## 本地 replay

在專案根目錄執行：

```sh
.venv/bin/python -B replay_573.py                 # 預設 math，每局前檢查變更
.venv/bin/python -B replay_573.py --bonus-first   # extra bet 與內購先播 Bonus
.venv/bin/python -B replay_573.py --source wire   # 固定原始結果
.venv/bin/python -B replay_573.py --no-browser    # 僅起本機 server
.venv/bin/python -B replay_573.py --rounds 2489894627000010573
```

預設本機 port 8574，與 capture 8573 分開。所有遊戲請求映到 127.0.0.1，server 不讀 live config、登入 URL 或 session key，也不向上游補資源；不需 VPN、sudo 或改 hosts。Chrome 使用獨立 profile，保留瀏覽器憑證驗證，不使用略過 TLS 檢查的旗標。周邊 VIP／排名等服務是明確的本地 stub。

請將基本注設成 **3,000 IDR**：一般／extra bet／兩種內購各有獨立樣本池。內購兩種實扣分別 150,000、300,000。`--bonus-first` 不會強行把一般局變成 Bonus；它將已有的 Bonus 移到各自池首。只指定某個內購單號時，其他下注／模式沒有樣本會回錯誤。不可用未擷取下注推導新結果。

math 模式每筆 SPIN 前檢查檔案變化，從 `math_adapter.py` 重新編碼。修改具名盤面、贏分、餘額、基本注與 purchase 會生效；首次新增的非零欄位按原 codec 的欄位順序編碼。`data.TotalWin` 與傳輸容器 `totalWin` 原本相同，單改其中一份會同步另一份；若兩份被改成互相矛盾的值則拒絕回放。JSON 損壞或不支援的請求不偷偷沿用舊結果。

extra bet 原始請求 f26 的有無與內容來自 replay_samples.json 的對應單號。真站回應沒有完整回填 f26，不能只依回應 echo 分池。已觀察的 UI context f25 零值可忽略，其餘未知欄位保留並參與匹配。內購 selector=0 的明確零／省略零可匹配；不同模式、旗標或未知值不混池。

這是「已擷取結果」回放，不是機率引擎：保留原局結果與 postMoney，餘額輪詢回同一餘額；只在循環／跨池需要時重寫單號使其單調，並保留 573 尾碼，不按目前餘額重算輸贏。修改 math 不改原始 wire 快照。停止時關閉專用視窗或啟動終端按 Ctrl-C；不會關其他 Chrome。

## replay 驗證

```sh
.venv/bin/python -B games/573/verify_replay.py --source wire
.venv/bin/python -B games/573/verify_replay.py --source math
.venv/bin/python -B games/573/verify_reload.py
```

wire 與 math 各驗 187 局及四池 wraparound，共各 191 次加密 SPIN，驗證 Ed25519、AES-GCM、完整 payload（只容許單號重寫）、餘額、兩個客戶端隔離與未知模式拒絕。熱載入測試只改暫存副本，驗證盤面／雙份總贏分／餘額／下注的變動、損壞 JSON 拒絕與恢復。報告見 replay_validation_wire.json、replay_validation_math.json、replay_math_reload_validation.json。

replay_sources.json 記錄兩次獨立 session 的簽章重驗與原包 SHA256；replay_samples.json 只含應用層 action／payload，不含原傳輸 token、公開金鑰、session key、GRV 或真站 URL。replay_asset_sources.json 記錄實際缺漏的共用語系／選單圖原 CDN 雜湊，不以假素材回 200。

2026-11-09 操作人員已確認進場、可轉局及 extra bet Bonus 演出與最後結算正常。兩種內購完整 payload 已通過加密回放測試，內購畫面未分別確認。紀錄見 replay_browser_validation.json；不能以後端加密測試通過代替畫面驗收。

## 貼圖格式與非 ASTC 裝置

2026-11-09 已補齊並驗證 2,444 個原始版本化貼圖：WebP 325、ASTC 325、PNG 1,768、JPG 26。涵蓋 gameLite 與當前共用 bundle；完整本地掃描 0 錯誤，全部經 replay HTTP 回 200，Content-Type／SHA256 一致。已確認排除 ASTC 的 WebP 偏好只修改回應、原始引擎未改；實體 Windows 畫面尚未驗收。

素材補齊工具會依原始版本化 bundle config、import metadata 的 `fmt` 與 native version，下載實際宣告的 ASTC／WebP／PNG／JPG。範圍包含 rc2 的 main、game、gameLite，以及已載入的共用 bundle。不能把 ASTC 改副檔名當 WebP，也不以轉檔或透明圖取代缺少的原始素材。

```sh
.venv/bin/python -B games/573/complete_texture_variants.py --download
.venv/bin/python -B games/573/complete_texture_variants.py  # 僅本地完整性／格式／雜湊檢查
.venv/bin/python -B games/573/verify_texture_variants.py    # 所有變體經本機 HTTP 驗證
```

`texture_variants.json` 列出每個檔案、來源 config/import、格式、SHA256 和失敗清單；只有失敗數為零才標記 complete。`texture_validation.json` 是本機 HTTP 全量驗證結果。原始圖檔以檔頭檢查實際格式，下載過程不覆蓋不同內容的既有檔案。補材階段可連原 CDN，replay 本身仍禁止上游 fallback。

一般啟動維持 Cocos 自動選格式。關閉既有專用 replay 後，可模擬不支援 ASTC 的路徑：

```sh
.venv/bin/python -B replay_573.py --bonus-first --texture-format webp
```

此選項只在本地 HTTP 回應中將 Cocos 貼圖偏好設為 WebP／一般圖片、排除 ASTC／PVR／PKM；磁碟上的原始引擎與素材不改動。也可選 `--texture-format png` 優先測 PNG／JPG。`/__replay_status` 的 texture_policy_applied 與 texture_requests 可核對實際路徑。這是 fallback 路徑測試，不代表已在實體 Windows 裝置完成畫面驗收。

## WebP 全專案批次驗證（2026-11-09）

現行版本已辨識的 WebP 325/325 檔通過格式、尺寸及 loopback HTTP 驗證。含保留歷史版本的完整目標為 325/325。詳見本款 texture_validation.json 與根目錄 artifacts/texture_webp_batch_20261109.json。 未覆蓋的 import packs／binary packs 分別為 210/3，仍列在報告；尚未做 Windows 實機完整畫面驗收。

## Git checkout / local-only files

Login config, authenticated captures, current_session pointers, profiles, logs and ZIPs are local-only. Original archive members and archive_manifest.json are tracked; replay reconstructs its ZIP load bundles locally. Install root npm dependencies and `npm ci --prefix games/545/runtime` before original-codec checks. See the root README for setup.


## 2026-11-24 唯讀素材盤點

本款`asset_validation.json`已依原始config/native/import清單核對，包含`9926e`隨機音效的原始名稱／副檔名與內容檢查，並以本款真正的本地replay server核對現有素材HTTP回應。報告也另列WebP結果。本份checkout仍有清單缺項／未解析packs，不能視為完整素材驗收通過；可選或歷史清單的缺項也不等同已證實的本模式請求失敗。本輪未下載或補檔，沒有修改math資料或重跑Windows實機。重查：`python3 -B routex/asset_batch_audit.py 573`；exit 1時查看報告中的缺口。總表見根目錄RUNBOOK。


### 2026-11-24 來源確認補檔後重驗

本輪累計補回 1156 個有原始 UUID／版本／副檔名或已驗證同檔來源的素材；未覆寫既有檔案。來源、SHA256及下載失敗記錄見 `asset_repairs.json`，剩餘逐檔清單見 `asset_unresolved.json`。原始清單仍缺 257 項；包含可選／歷史 bundle，不能直接視為當前模式必然會觸發的錯誤。

實際 replay HTTP：4512 項有效、0 項錯誤；WebP 325/325 通過格式、尺寸與 HTTP 核對。另有 220 筆未覆蓋項目（含未解析 binary packs／副檔名），所以未宣稱完整素材或 Windows 實機驗收。本輪未重跑瀏覽器長時間演出。
# 573 SDK 日期鎖相容修正（2026-12-03）

這版沿用 696 的 `_h` 環境旗標及 `_j` 原始來源還原方式；已通過使用者原生 Chrome 進場與至少 9 局一般連轉確認，replay 預設啟用。`--sdk-compat` 保留相容，診斷原始過期版本用 `--no-sdk-compat`。完整收據見 `sdk_validation.json`；這次不是 Windows 或新版 TADA 收包驗收。

給本地 AI 的操作與限制：

1. 先讀專案 AGENTS.md、RUNBOOK.md 及本款素材報告。平台 1837 對應 JILI **573**，入口為 `/rc2/`；不要混用其他款的 schema、幣別或登入 session。
2. 本次實際驗收的是封存入口： `rc2/index.badd3.js`、`application.49cb1.js`、`assets/main/index.ade01.js`。3.8 `versions.json` 指向 `bundle.83950.js`、`other/index.5a234.js`、`jiliMain/index.0c080.js`。三份 SDK 的來源 SHA256、精確判斷式及來源讀取位置在 `sdk_sources.json`；已逐檔與 1836 的既有方案核對為相同來源。
3. 在專案根目錄執行下列命令。Windows 將 `python3` 換成 `python`；靜態檢查還需要已安裝的 Node.js。不要執行其他遊戲的 prepare.py 覆蓋本款資源。

```sh
python3 -B games/573/verify_sdk.py
python3 -B replay_573.py --sdk-compat
```

4. `sdk_compat.py` 先驗全部來源雜湊，才生成 `games/573/replay/sdk_compat/` 的可重建私有副本。修正等長、可還原；不改 `static` 原檔、不改系統時間、Date 或全域 Function.prototype.toString。修正只限定 `/rc2/`、該次指定的本機 HTTP port 與列明主機；不適用 HTTPS 真站。載入 query 增加 `rc2_sdk=20261203-datefix1`，SDK HTTP 回應另設 no-store。
5. 使用啟動器開啟的專用原生 Chrome；不要拿普通 localhost 分頁通過／失敗替代此驗收。先確認主遊戲、實際 SDK 請求版本及錯誤紀錄，再測一般與已收的 extra Bonus、兩種購買回放。這些全部為離線 mock；不需要真 token、VPN 或真站點數。完成後關閉專用 Chrome，停止本次 server。
6. 若仍有 `j-002-00003`，先保存實際載入 URL 路徑（去掉登入憑證）、SHA256、console／server 記錄，查是否還有未覆蓋 SDK。若出現 `j-016-00079`，保留為另一個防護問題，不能宣稱日期鎖已驗收。不要把日期判斷全部改 true、修改全域 Date，或在未知版本上猜替換位置。
7. 本修正**沒有**處理 BRL／TADA 最新前端。此前 TADA 入口曾觀察到 `bundle.0e5f5.js`，不在本修正白名單內；對方若載入這版，須按該版原始檔重新定位與驗證，不能改檔名套用 83950，也不能把本地 IDR 樣本當成 BRL 實包。

本次驗證：三份來源完整還原與語法檢查通過，7 個環境範圍案例通過，未知來源拒絕；三份 SDK 的本機 HTTP 200、MIME、完整 bytes／SHA256 通過。187 局 math 與 wire 各測 191 次加密回放，協定／餘額／循環檢查通過。內建瀏覽器只載入第一份 SDK 後失去回應，server 留有 `j-016-00079`，不列為通過。另由使用者執行啟動器開啟專用原生 Chrome，三份 SDK 均載入，使用者確認進轉盤並提供 v_124_15 遊戲及轉局日誌截圖，後端至少 9 局成功一般轉局、unsupported=0、missing=[]。原生測試保留一筆無詳細內容的 generic error，未妨礙進場及連轉，原因尚未定位；extra Bonus 與兩種購買演出未於這次重驗，舊驗收不改日期。

素材另查：WebP 325/325 有效且 HTTP 通過；完整清單仍列 257 缺項、220 未覆蓋項，已存在資源的 replay HTTP 4512/4512 通過。清單缺項含歷史／可選依賴，不能推定全部會在當前模式觸發；亦不能稱完整素材或 Windows 實機已驗收。
