# 在自己的 Mac 上抓 588／644／859（平台 1843／1842／1841，THB）

2026-12-23 三款都以當時的官方版本實際抓到新局並驗證：

| 遊戲 | 官方版本 main | 實抓結果 |
|---|---|---|
| 588 | `5f98f` | 19 局：一般、三種特色購買、extra bet |
| 644 | `4dcb5` | 2 局一般局；新版特色局尚未取樣 |
| 859 | `aa5fe` | 1 局一般局；新版特色局尚未取樣 |

只看 math 或跑 replay 時，做第 1 步即可，不需要帳號或 VPN。

需要：macOS、Google Chrome、Python 3.9 以上、Node.js、可連巴西聖保羅的 VPN。
不要為這三款執行 `setup.sh`；那是 696 用的，會修改 `/etc/hosts`。

## 1. 安裝（專案根目錄，只做一次）

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements_capture.txt
npm ci --ignore-scripts
```

## 2. 放入登入設定（只做一次）

向 dyson 索取 `capture_config.thb.local.json`，放到要抓的遊戲目錄；三款內容相同：

```bash
for g in 588 644 859; do cp ~/Downloads/capture_config.thb.local.json games/$g/; done
```

檔名符合 `*.local.json`，git 會忽略。內含登入 token，不要 commit，也不要改檔名。

## 3. 找出自己的 VPN UUID（只做一次）

VPN 要先在 App 內選好巴西聖保羅，並讓它出現在 macOS 的 VPN 清單：

```bash
scutil --nc list
```

取該 VPN 那一行的 36 字元 UUID。

## 4. 每次抓包

先關 VPN，再執行（588 可換成 644 或 859）：

```bash
VPN_UUID=你的UUID ./webcapture.sh 588
```

- 關 VPN 時的網路出口必須在台灣，可用記憶體至少 4 GB，否則程式會直接停止。
- 專案資料夾名稱請維持 `jili_hack_tool`，程式靠它避免重複開抓。
- 程式會先登入、再連 VPN、最後開 Chrome。每場最長 900 秒。
- Chrome 會跳出本機自簽憑證警告，須自己按繼續；之後會黑畫面約一到兩分鐘（每場都重新下載素材），屬正常，不要關視窗。
- 每筆成功 SPIN 會立即寫入 `games/<ID>/math/`。轉完關閉該 Chrome 視窗即可。
- 三款都用同一個帳號 `player001`，不要兩個人同時抓。`tryplayer004brl` 不在此流程使用。
- 官方換版後程式會在開 VPN 前停止，並顯示 `codec is unverified`。這時須重建解碼：先用 `.venv/bin/python -B routex/oneclick_capture.py <gameID> --probe` 取得執行期字串，再依 `games/588/README.md` 的「官方再換版時」處理。
