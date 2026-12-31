---
name: taoyuan-water-monitor
description: 查詢台灣即時水情、雨量與淹水監測（taoyuan-water-monitor）的靜態資料（各區雨量/淹水、氣象署雨量站、路面淹水感測器）、本機跑 ETL 或預覽網站、或詢問其 API/MCP 整合方式時使用。非官方彙整參考資訊，非官方警戒或預警。
---

# 台灣即時水情、雨量與淹水監測 / Taiwan Water Monitor

創作者 Creator：HHHuang，MIT 授權。水利署 rasterMap（雨量 1~24h、淹水 0~6h）＋氣象署 O-A0002-001 雨量站＋桃園路面淹水感測器，經 Python ETL 產生靜態 JSON/GeoJSON，由 GitHub Pages（Leaflet）呈現。
Unofficial aggregation for reference only — not an official warning or alert service.

## 用途 / Purpose

- 查桃園 13 區累積雨量級距、淹水面積/中心、雨量站觀測、路面感測器水位高度。
- **沒有後端伺服器、沒有查詢 API**：對外介面就是部署網站 `data/` 下的靜態檔案（見下表），Agent 以 HTTP GET 讀取即可，不要假設有 POST/搜尋端點。
- There is no backend server or query API; the interface is the static JSON/GeoJSON files under `data/`.

## 安裝與啟動 / Install & run

```bash
git clone https://github.com/thorughbred78ai-svg/taoyuan-water-monitor.git
cd taoyuan-water-monitor
pip install -r requirements.txt        # CI 使用 Python 3.12
python src/main.py                     # ETL，輸出至 data/latest/（full 模式）
```

環境變數：`CWA_API_KEY`（選用，氣象開放資料平台授權碼；未設定時測站資料自動停用、其他功能不受影響）、`INUNDATION_PARAMS`（選用 JSON，預設 `{"region":"taoyuan"}`）、`ETL_MODE`（`full` 預設；`fast` 只更新測站＋路面感測器，需已有上次完整結果，否則自動改 full）、`ROAD_SENSOR_ALERT_HEIGHT`（預設 15）。

本機預覽（須先跑過 ETL 產生 `data/latest/`）：

```bash
mkdir -p _site/data && cp -r web/. _site/
cp data/boundary/taoyuan_districts.geojson _site/data/
cp data/latest/district_status.json _site/data/
cp data/latest/*.geojson data/latest/stations.json data/latest/road_sensors.json _site/data/ 2>/dev/null || true
python -m http.server -d _site 8000    # http://127.0.0.1:8000
```

GitHub Pages 部署：Settings → Pages → Source 選 GitHub Actions；`CWA_API_KEY` 以 repository secret 設定（見 README）。**授權碼只放 secret／環境變數，Agent 不得要求使用者貼在對話中、不得寫入任何檔案或輸出。**

## API 端點 / Endpoints（靜態檔案）

完整說明見 [docs/API.md](docs/API.md)。`$BASE` 為部署網站根目錄（GitHub Pages 網址或 `http://127.0.0.1:8000`）。全部唯讀、無登入、無 API key。

| 方法 | 路徑 | 用途 | 寫入？ |
|---|---|---|---|
| GET | `/` | 前端地圖頁（HTML） | 否 |
| GET | `/data/district_status.json` | 13 區雨量/淹水彙整（主要入口） | 否 |
| GET | `/data/stations.json` | 氣象署雨量站（未設授權碼時 `enabled:false`） | 否 |
| GET | `/data/road_sensors.json` | 路面淹水感測器 | 否 |
| GET | `/data/rainfall_h{1..24}.geojson` | 各延時雨量網格 | 否 |
| GET | `/data/inundation_h{0..6}.geojson` | 淹水範圍（0=目前，1~6=預測） | 否 |
| GET | `/data/taoyuan_districts.geojson` | 行政區界（13 區） | 否 |

```bash
BASE=https://thorughbred78ai-svg.github.io/taoyuan-water-monitor
curl -s "$BASE/data/district_status.json" | head -c 1000
curl -s "$BASE/data/stations.json" | head -c 1000
curl -s "$BASE/data/road_sensors.json" | head -c 1000
curl -s -o /dev/null -w '%{http_code}\n' "$BASE/data/rainfall_h1.geojson"
```

引用任何數值前**先檢查新鮮度**：`district_status.json` 的 `updated_at` 與 `rainfall_hours.<h>.window_start/window_end`、`stations.json` 的 `latest_obs_time`、`road_sensors.json` 的 `latest_data_time`，並在回答中註明資料時間，不要把舊資料說成即時。

## 輸入輸出 / I/O

- `district_status.json`：`updated_at`、`city`、`default_rainfall_hours`、`rainfall_alert`（1h/60mm）、`rainfall_hours`、`inundation_hours`、`districts[]`（每區 `name`、`rainfall{"1".."24":{mm,range,dry,coverage,alert}}`、`inundation{"0".."6":{area_km2,center}}` 及相容欄位）。
- `stations.json`：`enabled`、`station_count`、`latest_obs_time`、`stations[]`（`id/name/district/lat/lng/obs_time/rain{now,past10min,past1hr,past3hr,...}`）；停用時 `enabled:false`＋`reason`＋空陣列。
- `road_sensors.json`：`enabled`、`count`、`alert_count`、`alert_height`、`latest_data_time`、`sensors[]`（`id/name/address/lat/lng/height/data_time/district/alert`）。
- GeoJSON 檔可能不存在（該延時抓取失敗時不產生，前端以 optional 方式載入）：Agent 須處理 404，不要假設每個延時都有檔案。

## 限制與安全 / Limitations & safety

- **排程現況（依 workflow 盤點）**：`.github/workflows/update.yml` 目前 cron 為每 8 小時兩次（`0 */8`、`30 */8` UTC），且 `ETL_MODE` 判斷式使排程觸發皆走 `fast`（只更新測站＋感測器，雨量/淹水沿用快取的上次完整結果）；push 與手動觸發才是 `full`。README 描述的 30 分/5 分鐘週期與現行 workflow 不一致——**以檔案內 `updated_at` 為準**，勿宣稱即時更新。
- 雨量以級距呈現，1 小時圖門檻是否與 24 小時圖相同尚待 WRA 文件確認；淹水判讀假設「非透明像素＝淹水」，尚待官方圖例確認；測站警戒門檻（10/16 mm/h）與路面感測器門檻為面板自訂值，非官方標準。`dry_inferred` 為推論值，引用時須註明。
- 本站為自動彙整之參考資訊，**非官方警戒或預警**；防災決策請以水利署、氣象署、桃園市政府官方發布為準。
- 唯讀靜態檔案、無登入：不要對 `$BASE` 發送寫入請求（無此介面）；上游 API 請保持禮貌頻率，不要高頻輪詢。

## MCP

本專案**未內建 MCP server**。建議 tool 映射與 HTTP-to-MCP wrapper 範例見 [mcp/README.md](mcp/README.md)。
No built-in MCP server; see [mcp/README.md](mcp/README.md) for a suggested tool mapping and wrapper example.
