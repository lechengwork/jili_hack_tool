# 573 Windows：Init ret=211 排查

## 已核對的成功證據

2026-12-03 上午 macOS BRL UAT 成功 session：`20261203-103121-8ef2975b`。

- 玩家 `tryplayer004brl`，代理 `zh1`，BRL。
- LoginGame 回傳入口 **region=na**。
- 入口 query 的 gs 解碼為 `uat-wbslot-fd.tadagaming.com`。
- **實際瀏覽器遊戲請求**是 `uat-wbslot-fd-na.tadagaming.com/rc2/req`，69 筆 HTTP 200、驗章／解密通過。
- 正常進場，15 個成功 SPIN，含 extra bet、50×／100×各一次。
- 本次受管理 server／Chrome 均在 **10:43:22～10:43:23（UTC+8）** 結束。此後本工作沒有再啟動該帳號；不能據此保證其他人或其他 session 在 13:19～13:34 未使用帳號。

所以 `region=na` 及 `-na` host 與成功案例相同，不是單獨的失敗證據。之前交接文件只列入口 gs，未列 SDK 最終遊戲 endpoint，現已補充。

## 目前能判斷與不能判斷的事

接收方描述：SSO 成功，97% 收到 Init `ret=211`，簽章驗證通過、內容空。這表示至少有遊戲應用層回應；優先查初始化被拒絕的條件。不能直接歸因 Windows WebP／ASTC 缺檔，也不能直接宣稱 211 表示重複登入、帳號鎖定、餘額不足或地域限制：目前沒有本款官方錯誤碼語意證據。

「內容空」需具體區分：原始回應沒有 payload，或本地 decoder 因 ret 非零沒有展開 payload。保留原包於私人 session，記錄原始／解密 payload 長度及 envelope type、ret、seq，不輸出 key 或完整封包到公開報告。

## 請接收方 AI 依序執行

1. 暫停重複登入，先協調 `tryplayer004brl` 單人使用；精確停止自己之前建立的 capture／Chrome，保留 session 證據，不掃殺使用者 Chrome。
2. 核對已 pull 交接提交 `9803ba02` 或其後版本，並保留 Windows 移植差異。不要再把 patch 套一次，也不要混用其他遊戲或舊 IDR 初始化資料。
3. 新 session 使用全新 SSO URL 與金鑰，維持關 VPN取URL → 準備 → São Paulo確認 → 立即開專用視窗。保留原 URL 的 region／gs，不手動改路由；只映射 document 到 loopback，遊戲／BE host 不得映射到本機。
4. 確認前端是當次入口的完整版本，記錄 SDK、main carrier 及 codec hash；避免 v2 只更新部分 shared bundle 或沿用舊快取。核對未注入 replay/mock key、未改遊戲初始化 payload。
5. 記錄 LoginGame、SSO、首次 Init 的 UTC+8 時間及耗時；記錄三者 host／path、HTTP、業務狀態、region、apiId、幣別、Init type／ret／seq、驗章結果、payload 長度。只記 Token「有／無」，不記 Token 值。
6. 若仍有 211，在同一台 Windows、相同已確認 VPN、相同玩家單獨使用的條件下，做一次**原站對照**：完全停止 capture Chrome，另取全新 URL，透過未設 loopback resolver／未注入 shim 的獨立原生 Chrome 進場，由人員操作。不能重用已消耗 URL，也不能同時保留兩個登入。
7. 原站也失敗：優先將上述去憑證時間線與 Init ret=211 提交平台查帳號／上游初始化拒絕原因。原站成功、capture 失敗：比較 v2 的 resolver、SSO 與 Init request bytes、前端版本／注入差異，不先調整機率 schema 掩蓋錯誤。

對照測試每次只開一個新 session；不自動投注或購買。若原站能進場但需要 BuyFeature，由操作人員確認並操作 UAT 測試點數。

## 一鍵入口的範圍

可將環境檢查、私有設定核對、新登入、前端刷新、server／專用 Chrome、狀態收據及完整清理整合為一鍵；VPN 的確認仍須有明確閘門。Windows 入口須有 Job Object／等效程序樹管理、硬逾時及記憶體限制。

目前交付的是 macOS 已驗證工具及 Windows 移植說明，**尚未交付經 Windows 實機驗收的一鍵程式**。製作相容入口前，請先提供 v2 實際執行的 Python／PowerShell／bat 入口與 Windows 移植差異（去憑證），避免再建立一個與現有 v2 不一致的流程。一鍵化不能代替上述 211 原因定位。

請回傳去憑證診斷摘要及程式差異即可；Token、完整 SSO URL、GRV、key、原始私有 HAR／封包不要提交到庫。
