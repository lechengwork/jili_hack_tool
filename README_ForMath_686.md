# 平台 1840／JILI 686 幸運金幣 Unlimited Fortune™

Fortune Coins Unlimited Fortune™ 的機率交付位於 `games/686/`（以 JILI 原始 gameID 分目錄）。

- [98 筆逐局 math](games/686/math/)
- [介面、欄位依據與樣本缺口](games/686/math/INTERFACE.md)
- [math proto](games/686/math_686.proto)
- [雙向 adapter](games/686/math_adapter.py)：`wire_to_math`／`math_to_wire`
- [本次驗證結果與 SHA256](games/686/math_handoff_validation.json)

幣別 IDR；一般 97 局、特色購買 1 局。保留後續 UFCoin 命名更新；f4／f5 等未確認語意仍列於介面文件，不猜測。

```sh
python3 -B games/686/verify_math.py
```

2026-12-02 核對：98/98 完整回應及內嵌請求 byte round-trip，98/98 math→wire→math，proto／adapter 一致。這次僅交付 math 與介面；原始登入憑證、session、金鑰及素材不包含在此次提交。
