# JILI 573：BRL／TADA 新場次收包交接給本地 AI

日期：2026-12-03（Asia/Taipei）。請先閱讀接收方專案的 `AGENTS.md`、`RUNBOOK.md`、`account_registry.json`，再依本文件實作。目標是登入 BRL UAT、取得**新的真實測試場次**並即時輸出 math；本地 replay 成功不能代替此驗收。

本文件和 patch 不含 Token、SSO URL、登入金鑰或原始私人封包。請在接收方本機取得憑證，不要把憑證貼回對話、報告或版本庫。

**從本庫 pull 最新版本者：相關程式已一併提交，不需再次套 patch。** 直接從第 3 節設定私人帳號，再完成第 5 節的 Windows 移植與驗收。第 2 節的 patch 流程僅供另一份尚未更新的 v2 工作區移植使用。

## 1. 已驗證的帳號及遊戲對應

| 項目 | 值 |
| --- | --- |
| 遊戲 | 幸運金幣2／Fortune Coins 2 |
| 需求平台標籤 | 1837 |
| JILI 原始 gameID／資料夾 | 573／`games/573/` |
| LoginGame 完整 game_id | `111000573` |
| 玩家 player_id | `tryplayer004brl` |
| 幣別 | BRL |
| 代理代碼 | `zh1` |
| Token 來源列 | JF 表的 `JFS-BRL`，帳號 `jfsbrlaa` |
| 登入 API | `POST https://aggregate.gamejar.cc/api/LoginGame` |
| 環境 | UAT，不可兌現的測試點數 |

來源見 `account_registry.json`，或[帳號清單 JF 表](https://docs.google.com/spreadsheets/d/1-I-ywq-O9S8NI8-jGxqaFnEKXcX3eSKv0wApKgpa-bo/edit#gid=195535908)。目前 JFS-BRL 在第 8 列，Token 在 E 欄；讀取時仍須核對列標籤，避免表格插列後取錯。不要改用 THB／USD Token 配 BRL 玩家。

使用者已手動提交 1,000,000 BRL 測試額度；本輪驗收結束的已驗章餘額為 **999,923.8 BRL**。這是當時快照，不代表現在餘額或帳號空閒。新 session 前先協調使用權，不可與另一個 AI 同時登入這個玩家；本文件不要求再次充值。

## 2. 交付檔案及 patch 套用

請把本文件與同目錄的 `capture_tools_20261203.patch` 一起交給接收方。可另附 `capture_validation_20261203.json` 作為 macOS 已完成驗收的去憑證收據。

Patch SHA256：

```text
bd79e31c43dc57678071c239c7f88ef173387cb102500cec27887998ccb04080
```

Patch 有 23 個檔案差異，涵蓋 BRL 範例、新登入、路由核對、前端刷新、原始 codec 核對、收包、即時 math、finish，以及既有 replay 的 SDK 相容與幣別隔離。**不含**本機私人設定、webcap sessions、金鑰、本輪新增 math 資料及完整靜態素材。

在接收方專案根目錄先記錄現有改動，備份受影響的工作檔；不要重設或覆蓋機率團隊已修改的 math。檢查：

```powershell
Get-FileHash .\games\573\capture_tools_20261203.patch -Algorithm SHA256
git status --short
git apply --stat games/573/capture_tools_20261203.patch
git apply --check games/573/capture_tools_20261203.patch
```

只有正向檢查通過且已審閱差異，才執行：

```powershell
git apply games/573/capture_tools_20261203.patch
```

若正向失敗，可用 `git apply --reverse --check games/573/capture_tools_20261203.patch` **只檢查**是否已套用；不要因此執行反向套用。兩邊都不通過表示版本或局部修改不同，需逐檔移植。

對方的 `jili_hack_tool_v2` 不在來源機上，不能保證直接套用成功。請將功能接到 v2 現有的登入、代理與受管理瀏覽器入口，保留本款協定及驗證。禁止用強制覆寫、`git reset --hard`、`git clean` 或任意刪檔來消除衝突。本次不需部署或推送。

## 3. 私人 BRL 設定

複製 `games/573/capture_config.brl.example.json` 為同目錄的 `capture_config.brl.local.json`，只在私人檔案填入現有 JFS-BRL Token。若已有私人檔，先核對內容，不直接覆蓋。不要改根目錄共用 `config.json`。

```json
{
  "capture_currency": "BRL",
  "capture_account": {
    "player_id": "tryplayer004brl",
    "currency": "BRL",
    "agent": "zh1",
    "provider_game_id": 573
  },
  "login": {
    "enabled": true,
    "url": "https://aggregate.gamejar.cc/api/LoginGame",
    "method": "POST",
    "headers": {
      "Content-Type": "application/json",
      "authorization": "bearer <在本機填入JFS-BRL的Token>"
    },
    "body": {
      "device": 1,
      "language": "zh-CN",
      "player_id": "tryplayer004brl",
      "game_id": "111{gameid:06d}"
    },
    "token_path": "data.game_url"
  }
}
```

`game_id` 是既有登入工具的格式字串，傳入 573 後應實際送出 `111000573`。先確認 v2 是否使用同一個格式化介面；不要把字串模板原樣送給 API。

私人設定、`login_session.local.json`、`pending_launch.local.json`、webcap 原包、SSO／GRV、key、Chrome profile 必須排除交付與版本控制。Windows 的 chmod 不等同 POSIX 權限保護，請放在僅該操作人員可存取的目錄並確認 ACL。

## 4. 日期鎖與前端：本次實際採用的方法

本次真站新場次**使用該次入口的當前原始 TADA 前端**，沒有將封存 replay 的日期補丁套到上游流量。

2026-12-03 成功登入的實際來源如下；下一次仍應以新 LoginGame 的原始回傳為準，經 allowlist 核對，不能自行猜 host：

| 角色 | 本輪來源 |
| --- | --- |
| document | `https://uat-wbgame.tadagaming.com/rc2/` |
| be | `uat-wbwebapi.tadagaming.com` |
| gs | `uat-wbslot-fd.tadagaming.com` |
| platform | `uat-platform.tadagaming.com` |
| apiId | `10510` |
| shared SDK | `bundle.0e5f5.js` |
| 其他版本 | other `8f015`、tadaMain `f95a7`、extra `ed9ff` |

**region 與實際遊戲 endpoint 補充（13:37 回報後核對）：** 上午成功 session 的入口也是 `region=na`。上表 `gs` 是入口 query 解碼值；瀏覽器實際送出的 69 筆遊戲請求全部為 `https://uat-wbslot-fd-na.tadagaming.com/rc2/req`，均 HTTP 200 並完成簽章驗證。不要因實際 host 多了 `-na` 就改回無區域 host，更不要把 `region=na` 自行改成 br。region 參數與 São Paulo VPN 出口是不同層次；保留原站回傳與 SDK 選路結果。

`capture_profile.py` 會解析並核對回傳 query 的路由（包含反轉 host 表示），拒絕未知路由及重複關鍵參數。不要沿用舊 IDR／JILI 固定 host，也不要自行把 apiId 改成另一個帳號的值。

`refresh_capture_assets.py` 依本次入口取得版本表、config、shared bundles、main carrier，抽出原始 `rcProto2`，逐欄比對本款 schema。相同檔名不代表相同內容。本輪 `rc2/assets/main/index.ade01.js` 的 SHA256 為：

```text
6005233a6406cb2ef552d0d4838819cb3cb5830538c54849a32ca3675f1858b7
```

本輪確認原始 codec 為 7 個 message／36 個欄位，與本款既有 schema 相符。之後若不同，必須保留來源、分析差異並阻止看似成功的 math，不能硬改版本或跳過驗證。

過去 696／封存 573 replay 的方法實際是 `_h／_j` 相容層，不是通用 `_L` 開關。`sdk_compat.py` 只接受已核對 hash 的舊 SDK，處理本地 replay 範圍；舊組合為 bundle `83950`、other `5a234`、jiliMain `0c080`。**不能把這組補丁直接套到當前 `0e5f5`。**

若新場次遇到 `j-002-00003`，先核對瀏覽器真正載入的 SDK URL、bytes/hash、快取及 document origin，刷新該次完整前端來源；不要混用舊 shared bundle、回撥全域時間或把舊 replay 補丁當作真站修復。離線 replay 的日期鎖及真站收包，必須分開驗收。

## 5. Windows 必須先改的部分

以下 macOS launcher／supervisor 不能原樣在 Windows 執行。請先移植，再進行第 6 節。

| 項目 | Windows 要做的事 |
| --- | --- |
| Python 路徑 | 改用接收方虛擬環境，例如 `.venv\Scripts\python.exe`，不可保留 `.venv/bin/python` 或 `/Users/...`。 |
| Chrome | `open_capture.py` 的 macOS Chrome 絕對路徑改為實際 Windows Chrome 或 v2 既有 launcher；每次使用專用 profile。 |
| 程序與記憶體監控 | `ps`、`os.killpg`、POSIX signal、`start_new_session` 需換成 Windows 的等效管理。`run_capture_server.py` 的 `/usr/lib/libproc.dylib`、`proc_pidinfo`、`SIGALRM`／`signal.alarm` 不適用 Windows。 |
| 生命週期 | 用 Windows Job Object 或 v2 等效受限機制管理完整 server／Chrome 子程序樹及 watchdog。單獨建立 process group 不足以取代完整子程序回收。不得用 `taskkill /IM chrome.exe` 掃殺使用者瀏覽器。 |
| UTF-8 | JSON、原始 JS、log 的 Python 文字 IO 及 subprocess 解碼明確指定 UTF-8；可在專用終端設定 `PYTHONUTF8=1` 並用 `-X utf8`。子程序須繼承，不能讓系統預設編碼破壞中文或 JS。 |
| 原子發布 | `live_math_573.py` 用同目錄暫存檔、fsync、`os.link` 作不覆寫發布；須在實際目標磁碟驗證 hard link 支援與權限。失敗時停止並報錯，不能退回會覆蓋同單號的 replace 或刪除重寫。 |
| Node 相依 | 目前 require 指向根目錄 `node_modules/acorn` 及 `games/545/runtime/node_modules/protobufjs/minimal`。後者只是共用 protobuf runtime，並非使用 545 schema；v2 可調整模組位置，但必須使用 573 原始 codec。 |
| TLS | server 預設讀 `dist124/cert.pem`／`key.pem`；保留瀏覽器憑證檢查。操作人員自行核對本機代理安全提示，不能加入忽略憑證錯誤旗標。 |
| 路徑 | 使用 `Path`／絕對 session 路徑，確認 import、require、cwd，避免 Windows 分隔符或空白路徑造成誤讀。 |

參考：[Windows Job Objects 官方說明](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects)、[Python os.link](https://docs.python.org/3/library/os.html#os.link)。

受限執行預設沿用本輪：server 硬逾時 900 秒、512 MiB；Chrome 硬逾時 900 秒、程序群組總 RSS 1536 MiB、JS heap 512 MiB；同時只跑一組本款 capture。啟動前檢查可用記憶體及其他有效測試，記錄任務名、開始時間、PID／Job、cwd、log／產物位置。結束、逾時、失敗或中斷都必須回收自己擁有的完整程序樹及可重建 profile。

Windows 可能請求 WebP，macOS 曾請求 ASTC；必須取原站**同 UUID／版本的真實格式**，不能改副檔名或用佔位檔。既有封存素材的 WebP 報告不能代替當前 TADA 全素材清單，也不能代替 Windows 演出驗收。

## 6. 抓新場次流程（Windows PowerShell）

以下從專案根目錄執行。`open_capture.py` 必須先完成上述 Windows 移植；server 則使用接收方已實作的 Windows 受限入口。不要直接啟動未移植的 Darwin supervisor。

### A. 先讓瀏覽器待命

在專用終端 A：

```powershell
$CapturePython = (Resolve-Path .\.venv\Scripts\python.exe).Path
$env:PYTHONUTF8 = "1"
& $CapturePython -X utf8 -B games/573/open_capture.py --wait-for-new-login
```

出現 `573 browser ready; waiting for a NEW login and confirmed VPN` 時，沒有立即彈窗是正常的；程式等待**新的登入 session**及其 `vpn_ready`。等待上限 900 秒，過期需重新開始。

### B. 關 VPN → 新登入 → 準備前端／server

在終端 B，實際關閉 VPN、確認台灣出口後：

```powershell
$CapturePython = (Resolve-Path .\.venv\Scripts\python.exe).Path
$env:PYTHONUTF8 = "1"
$env:LOGIN_RETRIES = "1"
& $CapturePython -X utf8 -B games/573/login_capture.py --config games/573/capture_config.brl.local.json
& $CapturePython -X utf8 -B games/573/refresh_capture_assets.py
```

每一步檢查退出碼，失敗就停止後續流程。新登入建立獨立 `webcap/<session>/` 與私有金鑰，不得從其他登入搬 key。若已有來源確定且同版本的 TADA session，可給 refresh 加 `--reuse-session <該session絕對路徑>`；工具仍須重新核對入口、版本、遊戲 config、carrier 及雜湊，不能手動抄整個舊 session。

啟動接收方**已移植的 Windows bounded server 入口**，其內部運行 `games/573/capture_server.py`，限制如上。保持它在受管理的前景／Job 中；核對 loopback `127.0.0.1:8573`、新 `current_session.txt` 與 `login_session.local.json` 指向同一個 session。不要在這份交接中假設 v2 的 supervisor 檔名或介面已存在。

### C. São Paulo → 放行待命視窗

連上 Brazil／São Paulo VPN，確認實際出口成功，**之後**才在本次 session 建立 marker。在終端 B／另一個專用終端執行：

```powershell
@'
import json
from pathlib import Path
launch = json.loads(Path('games/573/login_session.local.json').read_text(encoding='utf-8'))
session = Path(launch['capture_session'])
active = Path('games/573/current_session.txt').read_text(encoding='utf-8').strip()
assert Path(active).resolve() == session.resolve(), 'server/session mismatch'
(session / 'vpn_ready').touch()
print('VPN readiness marker written for current session')
'@ | & $CapturePython -X utf8 -B -
```

此 marker 是操作人員確認結果的閘門，不是 VPN 檢測器，不能提早建立。待命程式會開本次全新 URL，請盡快完成進場。每個登入只用一次 capture claim；失敗重試採新登入，不重用消耗過的 SSO URL。

真站 capture 只將 **document host** 映射至本機：

```text
MAP uat-wbgame.tadagaming.com 127.0.0.1:8573
```

`be／gs／platform` 保持原站 HTTPS。不可把離線 replay 的 `MAP *` 複製到真站 capture。URL 及 query 沿用 LoginGame 原樣回傳，不能手動拼接、分享或印出完整憑證 URL。

### D. 確認實際進場，再由人員操作測試局

HTTP 200 或畫面 99% 都不是登入成功證據。檢查本次 `capture_status.json`、已驗章初始化及網路診斷，實際幣別必須為 BRL，之後再由操作人員轉局。

建議驗收一般下注、extra bet、50 倍購買、100 倍購買；購買由操作人員在已授權的 UAT 視窗手動操作並等結算結束。至少確認每種模式的原始請求、實際扣款、全部 stage 及最後結算，不把 extra bet 當作購買模式。

每筆成功 SPIN 應即時完成：原包保存 → 驗章／解密 → 完整應用層 request／response byte round-trip → 本款 adapter → 原子不覆寫發布。觀察 `verified_success_spins`、`published` 同步增加，`errors` 為 0；不用等 finish 才看見 math。

## 7. 檔案、驗證與衝突保護

| 位置 | 用途 |
| --- | --- |
| `games/573/webcap/<session>/` | 私人來源、金鑰、原始封包、診斷及 session 原始 math；不交付憑證資料。 |
| `games/573/math/<單號>.json` | 給機率修改的完整回應 math。 |
| `games/573/request_math/<單號>.json` | 對應原始業務請求，辨認 extra／購買 selector；不是含金鑰的傳輸 envelope。 |
| `games/573/math_provenance/<單號>.json` | 來源幣別、hash、簽章與 round-trip 依據。 |
| `<session>/capture_status.json` | 即時成功 SPIN／發布／錯誤計數及幣別。 |

同單號工作檔若已由機率修改，必須保留；原始結果留 session 並記錄衝突，不能覆蓋或靜默略過。握手、心跳、餘額輪詢、失敗 SPIN、未驗章回應不能計入成功樣本。未知欄位與原始表示不可丟棄；schema 或 round-trip 失敗要留原包及明確錯誤。

另外以本次下載的原始 codec 獨立驗證，不能只依自身 adapter 自證。以下 `<本次session絕對路徑>` 先替換成真正的同一次 session：

```powershell
node games/573/analysis/check_current_payloads.cjs <本次session絕對路徑>/codec/rcProto2.factory.js <本次session絕對路徑>/math <本次session絕對路徑>/current_payload_validation.json
```

含空白的路徑請加引號。此檢查對照當前原始 codec；完整外層 payload 及原始請求的 byte round-trip 仍須一起通過，不能只驗盤面或 codec 內層。

結束時先關本次專用 Chrome，在本次 session 建立 `stop` 或請受限 supervisor 正常收尾；確認沒有繼續寫包，再執行：

```powershell
& $CapturePython -X utf8 -B games/573/finish_capture.py
```

finish 負責重驗、補轉、快照與彙整，不能變成首次生成 math 的必要步驟。它讀目前 session 指標，執行前再次核對，避免驗錯 session。

BRL 與歷史 IDR 分開記錄，禁止混幣別計算 RTP 或沿用 IDR 初始化餘額。新 BRL 局不會自動加入舊 IDR replay；若另做 BRL replay，需獨立驗收。

## 8. 常見問題定位

- **LoginGame：HTTP 200、code=0，但 game_url=null**：尚未拿到有效入口，先核對代理 Token、玩家、幣別及遊戲授權／上游路由，不是前端日期鎖的證據。原 THB／USD 的恢復狀態沒有在本輪證明；不要宣稱已修復。
- **MSG 103**：看本次 SSO 的實際業務成功狀態、Token 是否存在及後續已驗章初始化；HTTP 200 單獨不足。重新取得新 URL、縮短開窗等待並確認 São Paulo。前兩輪失敗、待命第三輪成功，尚不能斷言所有 MSG103 都是 VPN 或固定秒數過期。
- **沒有彈窗**：待命是否活著、是否真的有「新」登入、server session 是否相同、vpn_ready 是否在正確 session、是否已有 capture claim、是否超過 900 秒。不要只反覆按舊連結。
- **卡 99%**：先查素材下載／網路錯誤、server log、驗章初始化與幣別。首次下載曾停留後正常進場；不能單憑進度判斷日期鎖或登入失敗。
- **j-002-00003**：按第 4 節核對實際 SDK bytes，刷新完整當前來源；不要把 `83950` 的 `_h／_j` 假設套到 `0e5f5`。
- **Windows 圖像缺失**：核對原始 metadata 及平台請求的 WebP／其他替代格式，檢查真實檔頭、尺寸、MIME 與完整 bytes；不以 HTTP 200 或改副檔名冒充成功。

## 9. 來源機驗收證據與接收方完成標準

來源 macOS Chrome 已實際完成的新 BRL UAT session：`20261203-103121-8ef2975b`。

| 驗收項目 | 來源機結果 |
| --- | --- |
| 成功 SPIN | 15：一般 10、extra bet 3、50×／100×各 1 |
| 回應重新驗章／解密 | 69 筆通過 |
| finish 前即時 math | 15／15 |
| 完整原始請求及回應 round-trip | 15／15 |
| 當前 TADA 原始 codec 獨立核對 | 15／15 |
| 錯誤／衝突 | 0／0 |
| 50×購買 | 單號 `2527178680000020573`，13 stages，末段 BonusRemainRound=0 |
| 100×購買 | 單號 `2527180120000030573`，7 stages，末段 BonusRemainRound=0 |

基礎下注 1.2 BRL 時，本輪一般扣 1.2、extra 扣 1.8、50×扣 60、100×扣 120；兩次購買分別贏 75.6／45.6。這些是本款本輪實包證據，不可套用成其他款欄位或倍率。

**接收方必須自行補完 Windows／v2 驗收**：產生新的 session、原始實包、簽章與幣別證明、原始請求／完整回應 round-trip、當前 codec 比對、即時 math 時序、模式與結算，以及不覆寫已修改工作檔的測試紀錄。不得複製來源機收據當作 Windows 通過。

素材完整性、協定收包、瀏覽器演出、Windows 實機是不同項目。本輪新場次採按請求擷取素材，未聲稱完成當前 TADA 全部動態依賴圖。若要交付 replay，仍須依專案規則執行完整 metadata／native／隨機音效／平台格式及本地 HTTP 檢查，保留 asset_validation／texture_validation 與未覆蓋項目。

交付前停止精確屬於本次的 Job／PID 與專用瀏覽器，確認無存活子程序，記錄記憶體／swap 前後差異。保留原包、修正、驗收收據及必要 log，只清除可重建 profile／快取；未獲要求不要留下背景測試。最後報告 Windows 實測結果、已知缺口與清理結果，不附 Token、key、GRV 或完整登入 URL。
