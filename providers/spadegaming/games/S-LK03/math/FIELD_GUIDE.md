# S-LK03 欄位速查

欄位名稱沿用本款原始 JSON。前端別名來源是本版 v9common 的 FiledMap，不套別款 schema。PTS／THB 分開處理；以下包含母局、連消及免費局所有已出現路徑。

| 欄位路徑 | 型別 | 用途 | 依據程度 |
| --- | --- | --- | --- |
| `schema_version` | number | 本機 math 格式版本。 | 已確認／實包對照 |
| `provider` | string | 供應商名稱。 | 已確認／實包對照 |
| `game_code` | string | 供應商原始代碼 S-LK03；不是 CMS 平台 ID。 | 已確認／實包對照 |
| `round_id` | string | 回應 tnum 的字串表示；本回應交易單號，不與內部連消／免費局單號混用。 | 已確認／實包對照 |
| `round_id_source` | string | 工具記錄的單號來源。 | 已確認／實包對照 |
| `capture_session` | string | 來源 HAR 名稱；同一檔的登入、幣別與初始化獨立保存。 | 已確認／實包對照 |
| `currency` | string | 來源登入 acct.currency：PTS 或 THB。PTS 顯示 € 不等於 EUR，不混用帳本。 | 已確認／實包對照 |
| `command` | number | 原始應用層指令：604 一般 SPIN、606 BUY_FEATURE。 | 已確認／實包對照 |
| `complete` | boolean | 本樣本有成功完整回應；606 的 srs 最後免費局 spi=0。 | 已確認／實包對照 |
| `spinReq` | object | 原始請求；登入 token/sessionId 已替換為 LOCALMOCK，其餘欄位完整保留。 | 已確認／實包對照 |
| `spinReq.crd` | number | credit，原始下注組態，本批20；與 lba 共同構成觀察到的 tb。 | 已確認／實包對照 |
| `spinReq.line` | number | 原始 Ways 組態 200704；不是每局扣款要再乘的付費線數。 | 已確認／實包對照 |
| `spinReq.dmn` | number | 原客戶端拼字 domination，面額參數；不把它當固定外幣匯率。 | 已確認／實包對照 |
| `spinReq.gc` | string | 原始供應商遊戲代碼。 | 已確認／實包對照 |
| `spinReq.tb` | number | totalBet，本次動作的本金：一般為 2／4／80，購買為 100／200；直接來源幣值。 | 已確認／實包對照 |
| `spinReq.lba` | number | lineBetAmt，下注組態中的金額參數；樣本 tb=crd×lba。不要再乘 Ways 數。 | 已確認／實包對照 |
| `spinReq.fsp` | number | freeSpin 請求旗標／計數，本批0；未觀察非0獨立指令。 | 可判讀 |
| `spinReq.serialNo` | string | 通訊請求／回應配對序號；不是 round_id。mock 回傳當前客戶端的序號。 | 已確認／實包對照 |
| `spinReq.sessionId` | string | 去識別傳輸欄，固定 LOCALMOCK；不是機率輸入。 | 已確認／實包對照 |
| `spinReq.token` | string | 去識別傳輸欄，固定 LOCALMOCK；不是機率輸入。 | 已確認／實包對照 |
| `data` | object | 原始結果；保留所有內嵌連消、免費局與未知欄位。 | 已確認／實包對照 |
| `data.serialNo` | string | 通訊請求／回應配對序號；不是 round_id。mock 回傳當前客戶端的序號。 | 已確認／實包對照 |
| `data.code` | number | 服務端結果碼，0成功；失敗不算逐局樣本。 | 已確認／實包對照 |
| `data.tm` | number | 原始服務端 Unix 毫秒時間，不是賠率。 | 已確認／實包對照 |
| `data.tnum` | number | 服務端交易／子交易單號；頂層為本檔 round_id，lnw／srs 內是各自子結果，不當作另一筆本金。 | 已確認／實包對照 |
| `data.tw` | number | totalWin，這一層的贏分。頂層一般 SPIN 為該次總贏；購買局的免費總贏另包在 srs[].tw。lnw[].tw 已含在母層，不重複相加。 | 已確認／實包對照 |
| `data.blc` | number | 來源服務端回報餘額；本機回放使用獨立模擬帳本覆寫傳出值。 | 已確認／實包對照 |
| `data.ssb` | number | successBet，本層已接受本金；免費子局可為0。不把父子各層再累加扣款。 | 已確認／實包對照 |
| `data.rid` | number | roundId，內部模式／免費局關聯值；普通樣本0，不能拿它代替 tnum 當檔名。 | 已確認／實包對照 |
| `data.syb` | array | symbol，原始48格符號陣列，位置及0值原樣保留；0不擅自改成空格或 Wild。 | 已確認／實包對照 |
| `data.syb[]` | number | symbol，原始48格符號陣列，位置及0值原樣保留；0不擅自改成空格或 Wild。 | 已確認／實包對照 |
| `data.sbw` | array | symbolWins，符號／Ways 中獎明細；wn 已反映在所屬層 tw。 | 已確認／實包對照 |
| `data.lnw` | array | 原前端別名 lineWins；本款包含有序連消子結果，內有 rs、sbw、tw，不能套用一般付費線 schema。 | 已確認／實包對照 |
| `data.bmt` | number | baseMultiple，基本倍率。 | 已確認／實包對照 |
| `data.lps` | array | logicParams，客戶端邏輯／特殊表現資料，本批多為空；保留原始型別。 | 可判讀 |
| `data.lps[]` | object | logicParams，客戶端邏輯／特殊表現資料，本批多為空；保留原始型別。 | 可判讀 |
| `data.lps[].idx` | number | index，所在連消／免費模式物件的序號；不同層可有不同起點，不當局號。 | 已確認／實包對照 |
| `data.lps[].tp` | number | type，中獎類型原碼，本批N；其他值未驗證。 | 可判讀 |
| `data.lnw[]` | object | 原前端別名 lineWins；本款包含有序連消子結果，內有 rs、sbw、tw，不能套用一般付費線 schema。 | 已確認／實包對照 |
| `data.lnw[].tnum` | number | 服務端交易／子交易單號；頂層為本檔 round_id，lnw／srs 內是各自子結果，不當作另一筆本金。 | 已確認／實包對照 |
| `data.lnw[].idx` | number | index，所在連消／免費模式物件的序號；不同層可有不同起點，不當局號。 | 已確認／實包對照 |
| `data.lnw[].rs` | array | result，連消子步的48格結果；照原順序演出。 | 已確認／實包對照 |
| `data.lnw[].rs[]` | number | result，連消子步的48格結果；照原順序演出。 | 已確認／實包對照 |
| `data.lnw[].rsr` | string | resultRule，原始字串，觀察到 "[]"／"BUY"；不是 JSON 陣列，不能改型別。 | 已確認／實包對照 |
| `data.lnw[].sbw` | array | symbolWins，符號／Ways 中獎明細；wn 已反映在所屬層 tw。 | 已確認／實包對照 |
| `data.lnw[].sbw[]` | object | symbolWins，符號／Ways 中獎明細；wn 已反映在所屬層 tw。 | 已確認／實包對照 |
| `data.lnw[].sbw[].sb` | number | symbol，中獎符號代碼。 | 已確認／實包對照 |
| `data.lnw[].sbw[].ht` | number | hits，中獎命中數。 | 已確認／實包對照 |
| `data.lnw[].sbw[].wn` | number | win，該筆符號中獎金額，來源幣值。 | 已確認／實包對照 |
| `data.lnw[].sbw[].tp` | string | type，中獎類型原碼，本批N；其他值未驗證。 | 可判讀 |
| `data.lnw[].sbw[].bx` | array | box，中獎格子原始索引清單，保留位置與順序。 | 已確認／實包對照 |
| `data.lnw[].sbw[].bx[]` | number | box，中獎格子原始索引清單，保留位置與順序。 | 已確認／實包對照 |
| `data.lnw[].sbw[].ws` | number | wilds，原始 Wild 計數／資料，本批0；完整模式值域未確認。 | 可判讀 |
| `data.lnw[].sbw[].sd` | string | side，中獎方向，本批L。 | 已確認／實包對照 |
| `data.lnw[].mty` | number | multiply，該連消步倍率。 | 已確認／實包對照 |
| `data.lnw[].tw` | number | totalWin，這一層的贏分。頂層一般 SPIN 為該次總贏；購買局的免費總贏另包在 srs[].tw。lnw[].tw 已含在母層，不重複相加。 | 已確認／實包對照 |
| `data.lnw[].lpm` | array | logicParam，該子步邏輯資料，本批空；未捕獲內容不虛構。 | 可判讀 |
| `data.lnw[].wws` | array | 原始欄位；前端可見別名：wildWins。保留原值，完整作用域待確認。 | 待確認細節 |
| `data.lnw[].wws[]` | number | 原始欄位；前端可見別名：wildWins。保留原值，完整作用域待確認。 | 待確認細節 |
| `spinReq.bfs` | number | 購買免費局選項，本批5／10／15；與回應 srs 個數相符。 | 已確認／實包對照 |
| `spinReq.lvl` | number | level，購買級別，本批1／2／3；完整值域未驗證。 | 可判讀 |
| `data.lnw[].tkr` | string | ticketResult，逗號分隔的盤面文字；屬原始演出資料，不能把它當數字。 | 已確認／實包對照 |
| `data.srs` | array | spinResults，購買局的一整組免費局，保留順序及其內部連消；不各扣一次本金。 | 已確認／實包對照 |
| `data.srs[]` | object | spinResults，購買局的一整組免費局，保留順序及其內部連消；不各扣一次本金。 | 已確認／實包對照 |
| `data.srs[].tnum` | number | 服務端交易／子交易單號；頂層為本檔 round_id，lnw／srs 內是各自子結果，不當作另一筆本金。 | 已確認／實包對照 |
| `data.srs[].rid` | number | roundId，內部模式／免費局關聯值；普通樣本0，不能拿它代替 tnum 當檔名。 | 已確認／實包對照 |
| `data.srs[].idx` | number | index，所在連消／免費模式物件的序號；不同層可有不同起點，不當局號。 | 已確認／實包對照 |
| `data.srs[].tw` | number | totalWin，這一層的贏分。頂層一般 SPIN 為該次總贏；購買局的免費總贏另包在 srs[].tw。lnw[].tw 已含在母層，不重複相加。 | 已確認／實包對照 |
| `data.srs[].etw` | number | extraWin，原始額外贏分欄；本批0，與tw在其他模式的包含關係未驗證。 | 可判讀 |
| `data.srs[].syb` | array | symbol，原始48格符號陣列，位置及0值原樣保留；0不擅自改成空格或 Wild。 | 已確認／實包對照 |
| `data.srs[].syb[]` | number | symbol，原始48格符號陣列，位置及0值原樣保留；0不擅自改成空格或 Wild。 | 已確認／實包對照 |
| `data.srs[].lnw` | array | 原前端別名 lineWins；本款包含有序連消子結果，內有 rs、sbw、tw，不能套用一般付費線 schema。 | 已確認／實包對照 |
| `data.srs[].lnw[]` | object | 原前端別名 lineWins；本款包含有序連消子結果，內有 rs、sbw、tw，不能套用一般付費線 schema。 | 已確認／實包對照 |
| `data.srs[].lnw[].tnum` | number | 服務端交易／子交易單號；頂層為本檔 round_id，lnw／srs 內是各自子結果，不當作另一筆本金。 | 已確認／實包對照 |
| `data.srs[].lnw[].idx` | number | index，所在連消／免費模式物件的序號；不同層可有不同起點，不當局號。 | 已確認／實包對照 |
| `data.srs[].lnw[].rs` | array | result，連消子步的48格結果；照原順序演出。 | 已確認／實包對照 |
| `data.srs[].lnw[].rs[]` | number | result，連消子步的48格結果；照原順序演出。 | 已確認／實包對照 |
| `data.srs[].lnw[].tkr` | string | ticketResult，逗號分隔的盤面文字；屬原始演出資料，不能把它當數字。 | 已確認／實包對照 |
| `data.srs[].lnw[].rsr` | string | resultRule，原始字串，觀察到 "[]"／"BUY"；不是 JSON 陣列，不能改型別。 | 已確認／實包對照 |
| `data.srs[].lnw[].sbw` | array | symbolWins，符號／Ways 中獎明細；wn 已反映在所屬層 tw。 | 已確認／實包對照 |
| `data.srs[].lnw[].sbw[]` | object | symbolWins，符號／Ways 中獎明細；wn 已反映在所屬層 tw。 | 已確認／實包對照 |
| `data.srs[].lnw[].sbw[].sb` | number | symbol，中獎符號代碼。 | 已確認／實包對照 |
| `data.srs[].lnw[].sbw[].ht` | number | hits，中獎命中數。 | 已確認／實包對照 |
| `data.srs[].lnw[].sbw[].wn` | number | win，該筆符號中獎金額，來源幣值。 | 已確認／實包對照 |
| `data.srs[].lnw[].sbw[].tp` | string | type，中獎類型原碼，本批N；其他值未驗證。 | 可判讀 |
| `data.srs[].lnw[].sbw[].bx` | array | box，中獎格子原始索引清單，保留位置與順序。 | 已確認／實包對照 |
| `data.srs[].lnw[].sbw[].bx[]` | number | box，中獎格子原始索引清單，保留位置與順序。 | 已確認／實包對照 |
| `data.srs[].lnw[].sbw[].ws` | number | wilds，原始 Wild 計數／資料，本批0；完整模式值域未確認。 | 可判讀 |
| `data.srs[].lnw[].sbw[].sd` | string | side，中獎方向，本批L。 | 已確認／實包對照 |
| `data.srs[].lnw[].mty` | number | multiply，該連消步倍率。 | 已確認／實包對照 |
| `data.srs[].lnw[].tw` | number | totalWin，這一層的贏分。頂層一般 SPIN 為該次總贏；購買局的免費總贏另包在 srs[].tw。lnw[].tw 已含在母層，不重複相加。 | 已確認／實包對照 |
| `data.srs[].lnw[].lpm` | array | logicParam，該子步邏輯資料，本批空；未捕獲內容不虛構。 | 可判讀 |
| `data.srs[].sbw` | array | symbolWins，符號／Ways 中獎明細；wn 已反映在所屬層 tw。 | 已確認／實包對照 |
| `data.srs[].lps` | array | 免費子局的 logicParams，部分樣本含作用索引、符號與倍率，保留原始物件順序。 | 可判讀 |
| `data.srs[].spct` | string | specialType，本批免費子局 Free。 | 已確認／實包對照 |
| `data.srs[].fg` | object | freeGame，本層免費局狀態；父層摘要與各子局的剩餘狀態不可混用。 | 已確認／實包對照 |
| `data.srs[].fg.ibg` | boolean | 原始免費狀態布林；前端欄位表未定義此鍵，本批false，精確語意待確認。 | 待確認細節 |
| `data.srs[].fg.idx` | number | index，所在連消／免費模式物件的序號；不同層可有不同起點，不當局號。 | 已確認／實包對照 |
| `data.srs[].fg.spi` | number | spins，本層免費局數／剩餘狀態；本批最後 srs 免費局0。 | 已確認／實包對照 |
| `data.srs[].fg.csp` | number | currSpin，原始免費局目前進度數值。 | 已確認／實包對照 |
| `data.srs[].fg.mts` | number | multiples，免費模式倍率組態。 | 已確認／實包對照 |
| `data.srs[].fg.cmt` | number | currMutiply，原始前端如此拼寫，當前免費倍率狀態。 | 已確認／實包對照 |
| `data.srs[].fg.tw` | number | totalWin，這一層的贏分。頂層一般 SPIN 為該次總贏；購買局的免費總贏另包在 srs[].tw。lnw[].tw 已含在母層，不重複相加。 | 已確認／實包對照 |
| `data.srs[].fg.rmc` | number | remainingCount，原始剩餘次數狀態；完整作用域未驗證。 | 可判讀 |
| `data.srs[].fm` | number | freeMultiple，該免費局倍率欄。 | 已確認／實包對照 |
| `data.srs[].ssb` | number | successBet，本層已接受本金；免費子局可為0。不把父子各層再累加扣款。 | 已確認／實包對照 |
| `data.srs[].ste` | boolean | 前端原始狀態布林，本批true；精確語意尚無直接欄位別名依據。 | 待確認細節 |
| `data.srs[].lnw[].lpm[]` | object | logicParam，該子步邏輯資料，本批空；未捕獲內容不虛構。 | 可判讀 |
| `data.srs[].lnw[].lpm[].idx` | number | index，所在連消／免費模式物件的序號；不同層可有不同起點，不當局號。 | 已確認／實包對照 |
| `data.srs[].lnw[].lpm[].tp` | number | type，中獎類型原碼，本批N；其他值未驗證。 | 可判讀 |
| `data.srs[].lnw[].wws` | array | 原始欄位；前端可見別名：wildWins。保留原值，完整作用域待確認。 | 待確認細節 |
| `data.srs[].lnw[].wws[]` | number | 原始欄位；前端可見別名：wildWins。保留原值，完整作用域待確認。 | 待確認細節 |
| `data.srs[].lps[]` | object | 免費子局的 logicParams，部分樣本含作用索引、符號與倍率，保留原始物件順序。 | 可判讀 |
| `data.srs[].lps[].idx` | number | index，所在連消／免費模式物件的序號；不同層可有不同起點，不當局號。 | 已確認／實包對照 |
| `data.srs[].lps[].tp` | number | type，中獎類型原碼，本批N；其他值未驗證。 | 可判讀 |
| `data.srs[].lps[].syb` | number | 邏輯資料中的單一 symbol 代碼；不是48格盤面，依這一層前端 LogicParam 解讀。 | 已確認／實包對照 |
| `data.srs[].lnw[].lpm[].syb` | number | 邏輯資料中的單一 symbol 代碼；不是48格盤面，依這一層前端 LogicParam 解讀。 | 已確認／實包對照 |
| `data.fg` | object | freeGame，本層免費局狀態；父層摘要與各子局的剩餘狀態不可混用。 | 已確認／實包對照 |
| `data.fg.idx` | number | index，所在連消／免費模式物件的序號；不同層可有不同起點，不當局號。 | 已確認／實包對照 |
| `data.fg.spi` | number | spins，本層免費局數／剩餘狀態；本批最後 srs 免費局0。 | 已確認／實包對照 |
| `data.fg.csp` | number | currSpin，原始免費局目前進度數值。 | 已確認／實包對照 |
| `data.fg.mts` | number | multiples，免費模式倍率組態。 | 已確認／實包對照 |
| `data.fg.cmt` | number | currMutiply，原始前端如此拼寫，當前免費倍率狀態。 | 已確認／實包對照 |
| `data.fg.tw` | number | totalWin，這一層的贏分。頂層一般 SPIN 為該次總贏；購買局的免費總贏另包在 srs[].tw。lnw[].tw 已含在母層，不重複相加。 | 已確認／實包對照 |
| `data.fg.rmc` | number | remainingCount，原始剩餘次數狀態；完整作用域未驗證。 | 可判讀 |
| `data.fg.acti` | array | activeIndex，免費模式作用位置索引清單。 | 已確認／實包對照 |
| `data.fg.acti[]` | number | activeIndex，免費模式作用位置索引清單。 | 已確認／實包對照 |
| `data.lnw[].lpm[]` | object | logicParam，該子步邏輯資料，本批空；未捕獲內容不虛構。 | 可判讀 |
| `data.lnw[].lpm[].idx` | number | index，所在連消／免費模式物件的序號；不同層可有不同起點，不當局號。 | 已確認／實包對照 |
| `data.lnw[].lpm[].tp` | number | type，中獎類型原碼，本批N；其他值未驗證。 | 可判讀 |
