# 573 BuyFeature 50×／100×：各 30 筆新樣本

2026-12-03，macOS Chrome／TADA UAT 實際新轉局，由操作人員手動購買並確認最後演出、結算完成。這份資料可直接用於本款規則及核心程式研究，不需要先在 Windows 成功登入。

## 給本地 AI 的讀取方式

1. Pull 本庫最新 `master`，不需再套 `capture_tools_20261203.patch`。
2. 先讀 `games/573/buyfeature_batch_20261203.json`。其中 `buy50`、`buy100` 各 30 個**不同單號**，是本次指定樣本；不要把 Bonus 內的 stage 算成另一局。
3. 對每個 `round_id` 配對：
   - `games/573/math/<round_id>.json`：完整應用層回應及原始表示。
   - `games/573/request_math/<round_id>.json`：原始業務請求，保留 purchase 欄位及零值出現表示。
   - `games/573/math_provenance/<round_id>.json`：幣別、來源 session、簽章及 payload hash 證據。
4. 規格及工具沿用 `math/INTERFACE.md`、`math_573.proto`、`math_schema.json`、`math_adapter.py`、`request_adapter.py`。

```python
import json
from pathlib import Path

game = Path('games/573')
batch = json.loads((game / 'buyfeature_batch_20261203.json').read_text(encoding='utf-8'))
for mode in ('buy50', 'buy100'):
    assert len(batch[mode]) == 30
    for row in batch[mode]:
        rid = row['round_id']
        response = json.loads((game / 'math' / (rid + '.json')).read_text(encoding='utf-8'))
        request = json.loads((game / 'request_math' / (rid + '.json')).read_text(encoding='utf-8'))
        # 在這裡讀 request 與 response；研究時保留原始工作檔及未知欄位。
```

`_wire` 是原始表示 sidecar，不能丟棄。`math_adapter.math_to_wire()` 可還原完整回應應用層 payload，`request_adapter.math_to_request()` 可還原原始業務請求。加密傳輸信封中的 Token、私鑰、GRV 與一次性 SSO URL 不交付；原始證據保留在來源機私人 session。

## 已核對的輸入及來源

| 模式 | 本次新購買數 | 原始 request.purchase.selector | 基本下注 | 購買金額 |
| --- | ---: | ---: | ---: | ---: |
| BuyFeature 50× | 30 | 0 | 1.2 BRL | 60 BRL |
| BuyFeature 100× | 30 | 1 | 1.2 BRL | 120 BRL |

`purchase.f1` 在本批為 1。不得只憑回應 `Extra` 推論購買模式；以同單號原始請求為準。最後一段 `BonusRemainRound` 均為 0；完整 stage 數列在清單，不只留觸發盤面。

50×及前兩筆100×來自 `tryplayer004brl`。舊帳號隨後有兩筆已驗章 `ret=304`，伺服器明文為「session not found / valkey nil」；它們未計入成功樣本。後續改用新專用 BRL 玩家 `cap573brl1203a7`，由使用者加 5,000 測試點數後完成其餘 28 筆100×；新玩家本批沒有失敗 SPIN。切換玩家後各自使用獨立登入、金鑰與來源紀錄。

本次共收到 86 筆成功 SPIN：60 筆指定購買、26 筆一般局。一般局另行保留，不混入上述各30筆清單。另同步上午已驗收的15筆BRL資料，屬較早批次，也不計入這60筆。

## 驗證與限制

驗收收據是 `buyfeature_validation_20261203.json`。成功樣本均通過重新驗章／解密、完整原始 request／response byte round-trip，以及該次 TADA 原始 rcProto2 的獨立解碼、重編碼及具名欄位核對。當前 codec 為7個message／36個欄位；未知欄位與原始表示保留。每筆在 finish 前即時發布，同單號工作檔不同時拒絕覆寫。

`math_sources.json` 與逐局 provenance 區分歷史 IDR／新 BRL；整個 math 資料夾不是單一幣別，也不是只有這次購買樣本。不能混幣別計算金額或 RTP，不能由有限樣本宣稱理論機率。

本次是 macOS 真站 UAT 收包及封包驗證。不是 Windows 實機、全動態素材圖或新版 BRL replay 演出驗收。既有 IDR replay 仍隔離新 BRL 資料；研究這批封包不需要執行它。

## 後續本機再抓時

本次發現原1.5GiB Chrome群組上限會在正常載入時關窗，因此本款 launcher 的預設改為 **2.5GiB**，仍保留有界監控與完整清理。`--memory-limit-mib` 可在512～4096範圍指定；`open_capture.py`、`run_capture_server.py` 的 `--timeout-seconds` 可在60～3600秒指定，預設仍900秒。長批次可顯式指定3600秒，不是無限背景執行。

程式修改已在庫上，舊 patch 是較早版本的移植附件，不是最新整棵工作樹。Windows 的程序樹／Job Object、Chrome路徑及Darwin監控仍需依 `HANDOFF_BRL_TADA_AI_20261203.md` 移植；不要原樣執行macOS supervisor。帳號 `tryplayer004brl` 仍保留給機率端，本批臨時使用已結束，不能當作後續自動登入授權。
