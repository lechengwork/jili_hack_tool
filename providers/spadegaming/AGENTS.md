# SpadeGaming 倉庫約定

- 本次只處理使用者指定 S-LK03，其他遊戲仍待指定；不因清單、回放或導入而啟動官網擷取。
- 每款放 games/<供應商原碼>/。原生 JSON、command、金額、盤面及內嵌連消／免費局依本款實包與前端 FiledMap，不能套用 JILI 或其他 SG 遊戲。
- S-LK03 為600 GAME_START、604 SPIN、606 BUY_FEATURE；不以 start+10 推算。
- 每個來源登入獨立處理key／IV／幣別。PTS不是EUR；不混用THB帳本。不交付登入token、sessionId、原始HAR或session key；公開模板僅LOCALMOCK。
- 只有完整成功成對、解碼再加密與無損roundtrip通過的結果進math。300份只有結果的資料未列完整樣本。未知欄位保留，不推導機率。
- 不覆蓋機率改過的JSON；import_capture.py逐筆原子匯出並回報conflicts。不能為補數量虛構請求或結果。
- mock只綁127.0.0.1，無上游轉送及隨機補結果；按幣別、command和完整相關輸入分池，拒絕未擷取組合。
- 素材來源／SHA256與明確依賴清單放analysis；只取原版同路徑／版本，不填佔位或強制語系fallback。未驗動態依賴、語系／Windows／正式平台逐項列出。
