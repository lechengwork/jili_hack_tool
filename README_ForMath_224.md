# Go Rush（平台4104／JILI224）— 給機率團隊

請直接在 **[games/224/crashmath/](games/224/crashmath/README.md)** 填寫，形式與七上七下 `games/124/dicemath/` 相同：獨立Go module、零外部依賴、server只呼叫一個入口。

```go
out, err := g4104.GetCrashResult(&result.CrashInput{Version: approvedVersion})
// out.EndRate：本局未截位的爆點；其他封包／演出／兌現／餘額由工程處理。
```

2026-12-02 機率已完成：爆點分布照公司 aviator 5102，不截兩位；版本 `0800/0920/0960/0970/1050`。分布、RTP 與模擬報表見 [crashmath/README.md](games/224/crashmath/README.md)「爆點分布」。

共同規則：每母局只抽一次、雙下注區共用、raw EndRate保留float64精度。本專案v1明定兌現倍率嚴格小於爆點才成功、等於時失敗；這不是已驗證的原廠相等事件規則。UI裝飾可由工程產生，但倍率曲線、兌現、帳本、歷史與公平性資料不能各自亂數造值。

- [完整介面／待填位置](games/224/crashmath/README.md)
- [封包分工、邊界與畫面生成規則](games/224/crashmath/INTEGRATION.md)
- [交回與工程接線檢查表](games/224/crashmath/HANDOFF.md)
- [原始16局math與封包欄位](games/224/math/INTERFACE.md)

此交付未修改原始逐局資料、proto、adapter、replay或素材。機率完成後，工程仍須按合約另接新的產生器模式與房間／帳本狀態機。
