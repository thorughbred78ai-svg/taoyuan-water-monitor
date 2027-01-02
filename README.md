# Taiwan Water Monitor — Realtime water, rain and inundation

> **Maintenance status: frozen / 維護狀態：凍結。** No new features; security/dependency fixes only. For active development see [taiwan-water-hub](https://github.com/thorughbred78ai-svg/taiwan-water-hub) (Taiwan Water Hub). 本專案已凍結新功能，僅修安全與依賴問題；現役開發請見 [taiwan-water-hub](https://github.com/thorughbred78ai-svg/taiwan-water-hub)。


<a id="english"></a>

> **Pain point:** Taoyuan flood signals are scattered. This monitors realtime water levels, rainfall and inundation and publishes static JSON/GeoJSON for Leaflet maps.

[English](#english) | [繁體中文](#zh-tw)

**One-line install:** `git clone https://github.com/thorughbred78ai-svg/taoyuan-water-monitor && cd taoyuan-water-monitor  # see README below / GitHub Pages`

**Ecosystem:** [Taiwan GIS AI](https://github.com/thorughbred78ai-svg/taiwan-gis-ai) · [Gov Data MCP](https://github.com/thorughbred78ai-svg/taiwan-gov-data-mcp) · [Showcase](https://thorughbred78ai-svg.github.io/)

---

<a id="zh-tw"></a>

# taoyuan-water-monitor

# 台灣即時水情、雨量與淹水監測

水利署 rasterMap（雨量 1~24h、淹水 0~6h）＋ 氣象署 O-A0002-001（雨量觀測站）
→ GitHub Actions (Python) → 靜態 JSON/GeoJSON → GitHub Pages (Leaflet)

## 目錄
- `src/` ETL：`config` / `wra_client` / `cwa_client` / `stations` / `spatial` / `raster_processor` / `main`
- `data/boundary/taoyuan_districts.geojson` 行政區界（13 區）
- `web/` 前端（`index.html` + `style.css` + `app.js`）
- `.github/workflows/update.yml` 兩段排程並直接部署（失敗則保留上一版）：
  - 每 30 分鐘 **完整更新**（WRA 雨量 1~24h／淹水 0~6h ＋ 測站 ＋ 路面感測器）
  - 其餘每 5 分鐘 **快速更新**（僅氣象署測站 ＋ 路面淹水感測器；沿用最近一次完整更新的快取）
  - GitHub 排程為盡力而為，可能延遲；網頁「更新週期」(5/10/30/60 分鐘，預設 30) 只決定瀏覽器多久重新讀取一次

## 啟用步驟
1. Settings → Pages → Source 選 **GitHub Actions**。
2. （選用）Settings → Secrets and variables → Actions → **New repository secret**：
   名稱 `CWA_API_KEY`，值為氣象開放資料平台會員授權碼。未設定時測站功能自動停用，其他功能不受影響。
   授權碼只在 ETL 執行時使用，不會寫入任何輸出檔、日誌或前端。
3. （選用）Variables 設定 `INUNDATION_PARAMS`（預設 `{"region":"taoyuan"}`）。
4. 手動執行一次 workflow（Actions → Run workflow）。

## 輸出（部署到網站 `data/`）
`district_status.json`、`stations.json`、`road_sensors.json`、`rainfall_h1~24.geojson`、`inundation_h0~6.geojson`、`taoyuan_districts.geojson`

## 本機
```bash
pip install -r requirements.txt
CWA_API_KEY=xxxx python src/main.py          # 授權碼可省略
mkdir -p _site/data && cp -r web/. _site/
cp data/boundary/*.geojson data/latest/*.json data/latest/*.geojson _site/data/
python -m http.server -d _site 8000
```

## 已知限制
- 雨量以級距呈現；1 小時圖的門檻是否與 24 小時圖相同，尚待 WRA 文件確認。
- 淹水判讀假設「非透明像素＝淹水」，尚待官方圖例確認。
- 測站警戒門檻（10 / 16 mm/h）為面板自訂值，非氣象署官方標準。
- 本站為自動彙整之參考資訊，非官方警戒或預警。

## Telegram 查詢與推播範例

[`telegram/`](telegram/) 提供標準函式庫 Python Bot 範例：`/status`、`/district`、`/stations`、`/sensors` 指令查詢部署站靜態 JSON（13 區水情、雨量站、路面感測器）與新警戒訂閱推播。token 只走環境變數、chat id 白名單，詳見 [telegram/README.md](telegram/README.md)。

### Telegram query & push example

[`telegram/`](telegram/) contains a standard-library Python bot example: `/status`, `/district`, `/stations`, `/sensors` queries against the deployed static JSON (district status, rain gauges, road sensors) plus new-alert subscription pushes. Token via environment only, chat-ID allow-list; see [telegram/README.md](telegram/README.md).
## 授權 / License

本專案採用 MIT License，詳見 [LICENSE](LICENSE)。創作者：HHHuang。

This project is licensed under the MIT License. See [LICENSE](LICENSE). Creator: HHHuang.

## AI Agent / Skill / MCP

- **Skill**：[SKILL.md](SKILL.md) — AI agent 操作指南（觸發情境、ETL/本機預覽、靜態資料介面、限制與安全）。本專案無後端伺服器，對外介面為部署網站 `data/` 下的唯讀 JSON/GeoJSON；引用數值前須檢查檔案內 `updated_at` 等時間戳。本站非官方警戒或預警。
- **API**：[docs/API.md](docs/API.md) — 依實際 ETL 與前端盤點的靜態檔案表、curl 範例、欄位與排程現況。
- **MCP**：本專案**未內建 MCP server**；建議 tool 映射與靜態檔案 wrapper 範例見 [mcp/README.md](mcp/README.md)。

- **Skill**: [SKILL.md](SKILL.md) — AI agent operating guide (triggers, ETL/local preview, static-data interface, limitations & safety). No backend server; the interface is the read-only JSON/GeoJSON under `data/`. Check in-file timestamps before quoting values. Not an official warning service.
- **API**: [docs/API.md](docs/API.md) — static-file table inventoried from the actual ETL/front-end, curl examples, fields, and current update cadence.
- **MCP**: no built-in MCP server; see [mcp/README.md](mcp/README.md) for a suggested tool mapping and wrapper example.

---

## Offline behaviour / 離線行為

- 繁體中文：本機服務可離線啟動，但前端 CDN 資源與地圖圖磚需連網，離線時地圖可能空白、部分前端功能不可用；上游即時資料亦需連線至官方來源，斷網或來源失敗時資料無法更新、可能缺漏或過期，不得視為即時狀態或安全結論（無法判讀不等於安全）。本套未提供 service worker 離線快取。
- English: The local service starts offline, but CDN assets and map tiles need connectivity, so offline the map may be blank and some front-end features unavailable; upstream realtime data also requires reaching the official sources, and when the network or a source fails the data cannot update and may be missing or stale — never treat it as live state or a safety conclusion (cannot-judge is not safe). No service-worker offline cache is provided.
