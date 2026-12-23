# Fortune Garuda 500 JACKPOT — JILI 859／平台1841

指定 THB try2/player001；不得使用機率團隊保留的 tryplayer004brl。原始 gameID、入口與已驗章的 THB 初始化均已確認。

逐局結果為 `math/<原始單號>.json`；實際完整請求在 `request_math/`，證據在 `math_provenance/`。本款 `math_859.proto`、`math_schema.json`、`math_adapter.py` 提供雙向轉換；`fg5jp_859.proto`／`protocol_schema.json` 保留原始 fg5jpProto 六個訊息、44個欄位，不套用696或588結構。

`data` 是原始 `SpinAck`，保留大小寫與 PlateSymbol、PlateNum、NudgeReel／NudgeAdds、AwardDataVec、WheelResultOdds／WheelResultMults、各 Show*、JPPoolBefore 等所有原始欄位。`Extra`、`AwardTypeFlag`、`RTP` 等沿用原始名稱與數值，不猜 enum／bitmask／金額倍率或用有限樣本推導 RTP。data.RID／LID 是原廠 int32，與檔名所用外層 roundIndexV2 分開，不互相替代。

外層與請求只命名已觀察的線路欄位。`f6_bits` 與請求 `f1_bits` 保存 wire-type1 的64位原始位元，以十進位字串表示；SDK型別及財務語意尚未完整抽出，未將它們猜成餘額／下注或做金額換算。f2、f25 保留 bytes 整數陣列；spinReq 為伺服器回傳副本，輸入研究應使用真正的 request_math。

`_wire` 保留原始順序、存在性及未知欄位；`_unknown_fields` 列出未知欄位號／wire type／原始值。未知欄位唯讀，修改會拒絕編碼；不能丟棄 sidecar 後宣稱完整保真。int64／uint64／fixed64 使用字串避免精度損失。

每筆成功 SPIN 先驗章，再以原始 SpinAck codec 及本款 schema 比對、完整應用層／請求 byte round-trip，才原子寫入 math。不覆寫機率團隊改過的同單號檔；衝突保留在私人 session。首場舊診斷程序由被動 watcher 補即時輸出，原始 capture_status 中的診斷 BLOCKED 計數不等於 adapter 錯誤；以 live_math_status、正式逐局檔與 finish 收據為準。下一場 `./webcapture.sh 859` 已內建即時匯出。

原始 codec 的環境 guard 來自目前瀏覽器實測。隔離測試 harness 依原始 protobuf 函式的操作契約使用標準 JS builtin helpers；未宣稱混淆 helper 別名是由瀏覽器逐一量測。encode／decode 主體未改，18組獨立 .proto 比對與實包驗證通過，詳見 analysis/codec_schema_validation.json、analysis/adapter_validation.json。已驗證修改 PlateSymbol 後可往返原始 codec、未知欄位保留／拒絕編輯及 int64 邊界；未修改實際機率工作檔。

素材完整性、離線 replay、瀏覽器特殊演出及 Windows 實機尚待完成；目前不是完整交付驗收。新登入必須使用新URL及獨立 session／金鑰，不交付或提交私人設定、URL、GRV、金鑰及原始封包。


## 2026-12-04 擷取與回放狀態

73 筆 THB math 已完成獨立金鑰重推、驗章及完整請求／應用層 byte round-trip。來源與回放命令見本款 README；math 每次請求熱讀，未知欄位保持唯讀。已知素材清單及全部 3174 個鏡像檔通過真正 replay HTTP，WebP 219/219。原始及即時工作檔未被驗收測試修改。Windows、任意動態 URL 及完整 SDK 財務語意仍未驗收，最新驗收範圍以本節、README 與正式報告為準。

## 2026-12-23 新版擷取

官方新版封包格式與本文件相同，欄位不變；新增局數與驗證見 `games/859/README.md`。
