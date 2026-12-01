# Chicken Road Ice 前端核對

- 官網 launch 已核對 gameMode=chicken-road-new-year 與 host=chicken-road-new-year.inout.games，未推定 CMS 平台 ID。
- 舊版 API endpoint 來自此款 index.html 的 window.env.VITE_API_ENDPOINT=https://api.inout.games；Socket.IO 前端 fallback 使用同一 endpoint，path=/io。
- auth request 欄位 operator／auth_token／currency／game_mode；本款前端讀回應 data 當 JWT。金鑰只存本款 session。
- gameService 動作 bet／step／withdraw／get-game-state。前端 bet 輸入含 betAmount 字串（轉換後 toFixed(9)）、currency、difficulty，以及可能的 countryCode／tournamentId／bonus／rng；已取得 10 局實包；betAmount／coeff／winAmount 均保留字串，結果沒有 status，其他 optional 組合仍未驗證。
- step 前端使用 lineNumber；withdraw 無 payload。不能在沒有實包時把它當 MegaBlock schema。
- get-my-bets-history 使用獨立事件 gameService-get-my-bets-history；get-game-config、get-game-seeds 是讀取事件，不能充作機率樣本。
- 原版前端額外傳輸／第三方統計需在離線服務改成本機或停用；不能用線上 API fallback 冒充 mock。
