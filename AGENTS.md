# JILI 擷取專案長期規則

帳號與操作入口請先查根目錄 `account_registry.json`（來源試算表與 CMS、已觀察的帳號清單及使用註記）；可用連線工具直接重讀來源，不必每次請使用者開表。索引不存憑證，也不代表帳號即時空閒。

以下是使用者已確認、適用於後續每款新遊戲的固定需求。每次開始抓新款時先讀本檔與RUNBOOK.md，不要要求使用者逐款重申。

## 專案與遊戲資料夾

- JILI 遊戲放在同一個 jili_hack_tool 專案，以 `games/<JILI原始gameID>/` 區分；非 JILI 品牌依下方多品牌倉庫約定放置。
- 每款的程式、素材、擷取資料、mock、replay及驗證結果都放在該遊戲目錄；共用傳輸層可留在`routex/`，根目錄可保留既有慣例的啟動入口。
- 給機率團隊的逐局資料放在`games/<gameID>/math/<單號>.json`，介面說明放在`math/INTERFACE.md`，並提供該遊戲專用math proto及雙向adapter。
- 預設直接使用專案內的遊戲資料夾；除非使用者另行要求，不建立獨立交付ZIP、dist專案或額外完整複本。
- 靜態資源不能只保留 Mac 當次請求的 ASTC。每款交付／replay 驗證前，執行 `python3 -B routex/texture_variants.py games/<gameID>/static --report games/<gameID>/texture_validation.json`，依原始 metadata 檢查 WebP 替代檔；缺檔時準備階段用 `--fetch` 補原站同版本檔案並重驗。須檢查真實 WebP 檔頭、尺寸與本機 HTTP；不得改副檔名假裝格式，也不得把此檢查當作 Windows 實機完整驗證。報告中的未覆蓋 import packs 要保留說明。

## 每款 replay 的完整素材檢查

- 每款 replay 驗證／交付前，必須依當前入口引用的原始 config、UUID、版本表、import metadata／packs及程式內動態載入清單，核對本機所需素材是否齊全。不能只檢查當次瀏覽器請求過的檔案、WebP，或只試進場及少數SPIN。
- 範圍包含貼圖及平台替代格式、一般／隨機／延遲載入音效、異常副檔名的native檔、動畫、字型、語系、圖示與其他被引用資源；所有被引用的game與共用bundles都要檢查。
- 按原始UUID、版本與副檔名還原預期路徑，逐項確認檔案存在及內容有效，並經實際本地replay HTTP服務驗證狀態碼、適用的MIME與完整bytes。不能只用檔案數、HTTP 200或「沒有當場404」判定成功。
- 特別檢查`9926e`等隨機音效／native資源。545曾列出301個此類檔案但全部漏存，少數成功SPIN與162個WebP通過仍未發現。不得因檔名或副檔名奇怪就略過。
- 如欲以既有原檔補同內容的多個路徑，必須先確認本款原始metadata／程式中的檔名、副檔名與版本對應，以及來源內容雜湊；不得直接假設每款遊戲或所有音效都可使用同一份746-byte檔案。補檔須保留來源及逐檔驗證依據，不覆蓋內容不同的既有檔案。
- 不可將任意404改成成功、使用空白／佔位檔或改副檔名來掩蓋缺檔。缺檔／無效檔需修復並重驗；未能解析的import／binary packs、未取得原始副檔名或其他未覆蓋項目必須明列，不能宣稱完整素材驗收通過。
- 各款將素材檢查結果與缺口保存於`games/<gameID>/asset_validation.json`或該款既有等效報告，WebP另保留`texture_validation.json`；寫清各bundle的應有／存在／有效／缺少數量及HTTP檢查範圍。若工具尚未涵蓋某類素材，先補足該類核對或明確報告未驗證，不能以WebP報告代替。
- 現有唯讀批次核對命令為`python3 -B routex/asset_batch_audit.py`（目前支援545、573、200、224、461、664，可加指定gameID）。它會短暫啟動各款真正的本地replay server做HTTP檢查，結束後停止，不開瀏覽器、不連真站、不下載補檔。exit 1代表有清單缺檔或未覆蓋項目，不能當成全部通過；工具仍不是完整動態依賴圖或演出驗收。
- 完成清單檢查後仍需測試連續轉局、延遲／隨機資源與已收特殊演出，記錄missing／下載錯誤／關窗等現象。素材完整性、協定回放、瀏覽器演出及Windows實機驗收是不同項目，分別記錄，不互相代替。

- 已確認來源的補檔可用 `python3 -B routex/repair_asset_gaps.py --fetch`；只接受相同 UUID／版本／原始副檔名及通過內容檢查的原檔，不覆寫既有檔。各款保存 `asset_repairs.json` 來源／SHA256及 `asset_unresolved.json` 缺口；完成後重跑實際 replay HTTP。不能確認來源、原站缺檔或雜湊不符時明列，不猜檔名或填入通用佔位內容。

## 每筆SPIN即時輸出math

- 每筆成功SPIN完成解密與簽章驗證後，立即用該遊戲專用adapter轉成math JSON並寫入math資料夾，不必關遊戲，也不必等finish才匯出。
- 即時輸出前須確認完整應用層payload可byte round-trip，不能只驗盤面。
- math輸出採完整寫好後原子更名；已被機率團隊修改的同單號檔案不可直接覆蓋，原始結果保留在該次session中並回報衝突。
- 握手、心跳、餘額輪詢、失敗SPIN與未驗章回應不得充作成功math樣本。
- 解碼／schema／round-trip失敗時保留原始封包並記錄錯誤，不可靜默遺失欄位或產出看似成功的math。
- finish只負責工作階段的重驗、補轉、快照與彙整；不能成為首次產生math的必要步驟。
- 若正在執行的舊capture程序尚未載入即時匯出修正，可以用被動watcher補即時輸出，避免為更新而中斷使用者抓包；下次啟動應直接內建即時輸出。

## 新遊戲與真站流程

- 先核對平台代碼、遊戲名稱與JILI原始gameID，不可只憑平台編號建立錯誤對照。
- 沿用順序：關VPN → 取得新的一次性遊戲URL → 開Brazil／São Paulo VPN並確認連線 → 用新URL開啟專用抓包視窗。
- 每次新登入使用獨立session保存請求、隨機值與金鑰；不可混用不同登入或帳號的金鑰。來源幣別須記錄，不能混合幣別推導金額或RTP。
- 可以沿用已驗證的共用傳輸工具，但每款封包結構、schema及特殊模式都須以該款實包與原始codec確認，不可直接套用696或其他遊戲的欄位／倍率／enum語意。
- 保留未知欄位及原始表示；未確認的語意維持中性名稱並列出證據與缺口。
- 不把真站token、session key、GRV或含憑證原始請求放入交付資料或版本控制。

## 多品牌倉庫（2026-12-01 使用者指定）

- 本目錄兼作抓取資料倉庫。INOUT 三款與 SPRIBE Mines 分別在 `providers/inout/`、`providers/spribe/`；各品牌保留原本 `games/<原始代碼>/` 與品牌共用工具。JILI 原路徑與清單不改。
- 機率團隊先看根目錄 `PROVIDER_INVENTORY.md`／`provider_inventory.json`，核對 math、INTERFACE、schema／proto、adapter、capture、replay 及已抓局數。倉庫離線驗證為 `python3 check_provider_inventory.py --write-report`。
- 保留各款原生協定及金額單位；INOUT 使用 JSON schema，SPRIBE 使用 SFS typed wire／math proto。不得強套 JILI ID、加密、schema 或 VPN 流程。平台 ID 未核對填 null，不猜測。
- 本次是已授權四款的歸檔，不代表新遊戲／新回合擷取授權。來源工作區保留，倉庫副本不含私人 sessions、憑證、虛擬環境或執行 log；不連上游、不部署。後續機率修改以倉庫指定工作檔為準，不以來源重新複製覆蓋。
- 歷史素材／瀏覽器報告保留原日期與限制。本次歸檔驗證不等於全語系、完整動態素材或 Windows 驗收；缺口列在交付清單及各款報告。新增／擴充驗收仍應按本款原始 metadata 與實包確認。

## PP／SpadeGaming 倉庫補充（2026-12-01）

- 使用者指定PP ar1limboplus及SpadeGaming S-LK03一起歸檔，分別在 providers/pp、providers/spadegaming；來源保留，其他款不啟動。
- PP沿用原10局及adapter/mock；SG以兩份HAR補成31個完整成對動作（27 SPIN、4 BUY_FEATURE），不把300筆只有結果的資料冒充完整逐局樣本。
- SG PTS／THB分開，604／606及內嵌連消／免費局使用自己的JSON schema。其原始HAR、token、sessionId、AES key/IV不交付。
- 修改及重播以各款INTERFACE與FIELD_GUIDE為準，依清單執行整合驗證。這次歸檔本身不代表新增官網擷取或發布授權。
