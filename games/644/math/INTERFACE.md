# Gold Mine Express／淘金快車 — JILI644／平台1842

指定 THB try2/player001；不得使用機率團隊保留的 tryplayer004brl。當前原始 gameID、入口 `/gme/` 與已驗章 THB 初始化均已核對。

逐局結果在 `math/<原始單號>.json`，真正完整輸入在 `request_math/`，證據在 `math_provenance/`。本款 `math_644.proto`、`math_schema.json`、`math_adapter.py` 提供雙向轉換；`gme_644.proto`／`protocol_schema.json` 是原始 gmeProto 八個訊息、41欄位，不套用696、588或859的盤面／倍率／模式語意。

`data` 是原始 SpinAck，包含完整 RoundQueue、FreeTotalWin、TotalWin、RTP、RID、LID。各 RoundInfo 保留 PlateSymbol／PlateSymbolLog、ColumnFloat 的 PlateNum／PlateNumLog、AwardDataVec、Pots、Trains、Collects、FreeRemainRound／FreeNowRound／FreeTotalRound、各原始 Win 與 MaxFlag。不得將多 RoundQueue、火車／罐子／收集或免費演出壓成單張盤面。原廠 AwardTypeFlag／LastState 等 int32 數值照原樣保留，不猜 enum、倍率或財務換算。

SDK 外層 `f6_bits`、請求 `f1_bits` 保留 wire-type1 的64位原始位元，JSON為十進位字串；尚未完整確認 SDK 型別及財務語意，未將它們猜成餘額／下注或換算金額。f2、f25 保留 bytes 整數陣列，spinReq 為伺服器副本，不保證與真正輸入相同。data.RID／LID 的 int32 與外層 roundIndexV2 分開，不互相替代。

`_wire` 保存原始順序、存在性與未知欄位。`_unknown_fields` 明列尚未確認的 SDK 欄位號、wire type與原始值；保持唯讀，修改時拒絕編碼。已觀察到外層 f3 的8-byte值，未猜成另一財務欄位；不會在 round-trip 靜默遺失。不得移除 sidecar 後宣稱完整保真。uint64／fixed64 字串避免精度損失。

原始 codec 環境 guard 四個值均已由本次瀏覽器取得，含 positive 與 negative 條件。隔離 harness 依原始 protobuf 函式操作契約使用標準 JS helpers，未宣稱混淆 helper 別名逐一在瀏覽器量測；wire encoder／decoder 主體未改。24組獨立 .proto 比對與真實完整 payload round-trip通過；暫存物件的 RoundQueue 盤面修改可往返原始 codec，未知欄位保留／拒絕編輯通過，未更動機率工作檔。

每筆成功 SPIN 驗章、原始 SpinAck codec／完整應用層及請求 byte round-trip 通過後即時原子寫入 math。不覆蓋機率團隊改過的同單號檔，衝突保留在私人 session。首場診斷由被動 watcher 補即時輸出；原始 capture_status 的 BLOCKED 診斷計數不等於實際 adapter 錯誤，以 live_math_status及正式重驗收據為準。下一場 `./webcapture.sh 644` 已內建即時匯出。

每次登入使用新URL及獨立 session／隨機值／金鑰，私人URL、GRV、金鑰及原始封包不交付／提交。目前 replay 為21c8e；素材與畫面範圍見本款README及replay_browser_validation.json，共用素材原394個清單缺項已修復，動態／稀有模式限制另列。任意 computed/dynamic URL、全部隨機演出、SDK 財務語意與 Windows 實機仍未驗收；有限樣本不代表全模式、機率分布或 RTP 驗證。


## 2026-12-04 擷取與回放狀態

39 筆 THB math 已完成獨立金鑰重推、驗章及完整請求／應用層 byte round-trip。來源與回放命令見本款 README；math 每次請求熱讀，未知欄位保持唯讀。已知素材清單及全部 3499 個鏡像檔通過真正 replay HTTP，WebP 329/329。原始及即時工作檔未被驗收測試修改。Windows、任意動態 URL 及完整 SDK 財務語意仍未驗收，本節為13619歷史結果；最新範圍以下節及README為準。

## 2026-12-17：21c8e replay 與46局THB

39筆既有資料及12月14日新版7筆，三場獨立重推金鑰、174筆回應重新驗章、46個完整請求／回應byte round-trip通過。預設replay已更新21c8e／Cocos3.8.8；math／wire各92次加密回放、熱更新／非法math拒絕通過。操作者確認新版進場並正常轉完一局；其他模式本次未做新版畫面確認。資料及原廠codec契約保持，不從有限樣本推導RTP或全模式機率。這是補檔前的範圍；最新共用素材結果見下節。

## 2026-12-17 共用素材與其他已收模式複驗

原394個缺項已補齊；31份config／5,234清單項無缺少或未解析，6,364檔完整HTTP bytes通過。WebP703/703另加原metadata明列的PNG fallback；未改副檔名補假WebP。使用者確認฿3一般轉局及40倍購買、10局免費遊戲完整播放／結算฿20.70。後者原始請求含f23，只算購買Bonus；沒有自然Bonus樣本。math／wire各92次回放再驗通過，46個機率工作檔SHA不變。其他購買次數／未見EX／稀有模式／Windows不宣稱全覆蓋；版本表廣告但未觀察使用的SDK main a616e仍原站404，見asset_unresolved.json。

另逐項檢查4,861個原metadata宣告圖片格式，4,860存在；一個PNG備援原站仍404（同UUID ASTC／WebP可用）。完整格式驗證因此保持exit1，不能將UUID清單缺項0當成全部格式或所有平台通過。詳見asset_unresolved.json及image_variant_inventory.json。

## 2026-12-23 新版擷取

官方新版封包格式與本文件相同，欄位不變；新增局數與驗證見 `games/644/README.md`。
