# 瞬击行者+ / Limbo+

- 平台 ID：129092943；PP code：ar1limboplus。
- 已由 LoginGame → 原始前端 datapath → doInit symbol 核對。
- 2026-11-16：使用者手動產生 10 筆 doBet（5 勝／5 負）、5 筆 doCollect；幣別 IDR，c=2000、l=1、inp=200。
- 機率入口：[math/INTERFACE.md](math/INTERFACE.md)、逐局 `math/<rid>.json`、`math_ar1limboplus.proto` 與 `math_adapter.py`。

## 離線 mock

在專案根目錄執行：

```sh
python3 replay.py
# http://127.0.0.1:9094/game
python3 replay.py --rounds 929777464000
python3 replay.py --source wire
```

完全使用本機素材與已去除登入資料的 replay_data，不需要 VPN、真帳號或 hosts 修改。預設 math 熱載入；每個頁面有獨立本機 context 與模擬餘額。未捕獲輸入組合拒絕回放。

## 新增抓包

Python 3.9+，抓真站額外需要 `requests`。設定檔格式沿用既有 JILI login 區段，指定自己的私人設定檔可用 `--config`。

```sh
python3 capture.py ar1limboplus --config /absolute/path/to/config.local.json
# http://127.0.0.1:9093/game
```

每次執行建立獨立私人 session，自動取得新入口；不自動下注，操作人員在瀏覽器手動產生測試樣本。成功投注通過完整 request/response byte round-trip 後即時輸出 math；入帳補入同一局 settlement。Ctrl+C 停止。

```sh
python3 finish_capture.py
python3 finish_capture.py --watch
```

finish 用於補轉、重驗與彙整；watch 是被動補匯出，不會登入或下注。私人原始資料與金鑰都在忽略版本控制的 sessions。不要交付原始 session。

## 素材與卡點

原始載入器為 desktop build，common/desktop revision 469615；原檔以 SHA-256 content-addressed store 保存在 static/objects，URL／內容類型／雜湊在 static/manifest.json。所有已抓素材回放前都核對雜湊。只驗證此次桌機路徑；未宣稱 mobile、Windows 或其他素材變體完整。

最初卡 50% 是場景反序列化受到 User-Agent 綁定影響，不是缺圖。真站抓包代理將客戶端場景檢查對應至取得 HTML 時的 HTTP User-Agent；原始資源不被覆寫。離線 replay 用明確的 LOCALMOCK_CONTEXT 取代真站場景 context，僅在本機載入該 placeholder 時供給本機時間及 UA。遊戲 API 是本次捕獲的明文 key=value 協定，沒有套用 JILI crypto。

## 驗證

```sh
python3 games/ar1limboplus/math_adapter.py
python3 -m unittest test_replay -v
```

覆蓋完整 17 交換 byte round-trip、math/wire 各 20 局循環、入帳、重送去重、客戶端隔離、修改 math 熱載入、非法數值拒絕、未知欄位保留及本機 HTTP。來源與捕獲範圍見 capture_validation.json，前端驗證見 replay_validation.json。
