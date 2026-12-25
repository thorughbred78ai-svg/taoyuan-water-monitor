# Telegram 查詢與推播範例 / Telegram query & push example

以 Python 標準函式庫（免安裝套件）讀取本專案部署網站的靜態 JSON（`district_status.json`、`stations.json`、`road_sensors.json`），提供 Telegram 指令查詢與新警戒訂閱推播。本專案無後端伺服器；本站為自動彙整參考資訊，非官方警戒或預警，判斷新鮮度請看檔案內 `updated_at`。

A standard-library-only Python example that reads this project's deployed static JSON (district status, rain gauges, road sensors) for Telegram queries and new-alert subscription pushes. No backend server; not an official warning service — judge freshness from `updated_at` in the files.

## 安全 / Security

- Bot token 只從環境變數 `TELEGRAM_BOT_TOKEN` 讀取，**不要寫入 repo、不要貼到公開聊天室**。
- 只有 `TELEGRAM_ALLOWED_CHAT_IDS` 白名單內的 chat 可查詢與訂閱；未授權者僅能用 `/id` 取得自己的 chat id。
- 訂閱狀態存於本機 `telegram_subscriptions.json`（已列入 `telegram/.gitignore`），不含 token。

The token is read only from `TELEGRAM_BOT_TOKEN`; never commit it. Only allow-listed chat IDs can query or subscribe; others can only use `/id`.

## 啟動 / Run

向 BotFather 建立自己的 bot，然後：

```bash
export TELEGRAM_BOT_TOKEN='（向 BotFather 取得，勿寫入 repo）'
export TELEGRAM_ALLOWED_CHAT_IDS='（你的 chat id，多個以逗號分隔）'
python3 telegram/bot.py
```

不知道 chat id 時，先只設 token 啟動，對 bot 傳 `/id`，再把回覆值加入白名單並重新啟動。

可選環境變數：`WATER_MONITOR_BASE`（預設 GitHub Pages 網址，本機預覽可設 `http://127.0.0.1:8000`）、`TELEGRAM_PUSH_INTERVAL_SECS`（推播檢查間隔，預設 1800 秒）、`TELEGRAM_STATE_PATH`。

## 指令 / Commands

| 指令 | 說明 |
|---|---|
| `/status` | 13 區彙總與更新時間 |
| `/district [區名]` | 各區雨量／淹水 |
| `/stations [站名或區名]` | 氣象署雨量站 |
| `/sensors` | 路面淹水感測器 |
| `/subscribe [區名或關鍵字]` | 訂閱新警戒推播（以目前警戒為基準，不補推） |
| `/unsubscribe、/subscriptions` | 取消／查看訂閱 |
| `/id` | 顯示 chat id |

也可直接輸入「水情」「感測器」「雨量站」。

## 測試 / Test

```bash
python3 telegram/bot.py --self-test          # 離線邏輯測試
python3 -m unittest discover -s telegram -v  # 單元測試（含 mock 推播去重）
python3 telegram/bot.py --dry-run            # 執行查詢路徑並印出，不連 Telegram
```

## 限制 / Limitations

- 範例採 long polling、單機 JSON 狀態，適合個人／小規模使用；多人正式服務請改 webhook、資料庫與權限控管。
- 推播依警戒地點 id 去重：同一區／感測器持續警戒只推一次，解除後再出現才再推。雨量級距、淹水判讀與警戒門檻的假設見主 README「已知限制」；上游延遲或資料站未更新時不會有新推播。
- Pushes de-duplicate by alert place: a continuing alert pushes once and again only after it clears and returns. See the main README for rainfall/inundation assumptions.
