# API 說明 / API Reference — taoyuan-water-monitor

依 `src/main.py`、`src/config.py`、`web/app.js` 與 `.github/workflows/update.yml` 實際盤點。本專案**沒有後端伺服器與查詢 API**（非 axum／非任何 Web 框架）：Python ETL 產生靜態 JSON/GeoJSON，GitHub Actions 部署到 GitHub Pages，前端以 `fetch` 讀取 `data/` 下檔案。Agent 的介面就是這些靜態檔案，全部 GET、唯讀、無登入、無 API key。
Inventoried from the actual ETL and front-end code. There is no backend server or query API; the interface is the static JSON/GeoJSON files under `data/`, all read-only GET with no authentication.

`$BASE` = 部署網站根目錄（GitHub Pages，例如 `https://thorughbred78ai-svg.github.io/taoyuan-water-monitor`，或本機預覽 `http://127.0.0.1:8000`）。除下表外無其他路徑；`status.json`、`rainfall_statistics.json`、`inundation_statistics.json` 只存在於 ETL 輸出目錄 `data/latest/` 與 CI artifact，**不部署到網站**。

| 方法 Method | 路徑 Path | 說明 Description |
|---|---|---|
| GET | `/` | 前端地圖頁（`web/index.html`） |
| GET | `/data/district_status.json` | 13 區雨量/淹水彙整（主要入口，必有） |
| GET | `/data/stations.json` | 氣象署雨量站（optional） |
| GET | `/data/road_sensors.json` | 路面淹水感測器（optional） |
| GET | `/data/rainfall_h{1..24}.geojson` | 累積雨量網格（延時 1~24 小時，optional） |
| GET | `/data/inundation_h{0..6}.geojson` | 淹水範圍（0=目前，1~6=預測，optional） |
| GET | `/data/taoyuan_districts.geojson` | 行政區界（13 區） |

optional = 該來源失敗或未啟用時檔案可能不存在（404）或內容為 `enabled:false`；前端以 optional 載入，Agent 亦須容忍。

## GET /data/district_status.json

```bash
curl -s "$BASE/data/district_status.json"
```

主要欄位：`updated_at`（ETL 執行時間，UTC ISO）、`city`、`default_rainfall_hours`、`rainfall_alert{hours,mm}`、`rainfall_cell_size_m`、`rainfall_legend_configured`、`rainfall_hours{"1".."24":{available,window_start,window_end|message}}`、`inundation_hours{"0".."6":{available,data_time,message}}`、`inundation_available`、`districts[]`。

`districts[]` 每筆：`name`、`rainfall{"<h>":{mm,range,dry,coverage,alert}}`（`mm`/`range` 為級距判讀，`dry` 為透明像素推論）、`inundation{"<h>":{area_km2,center}}`，及相容欄位 `rainfall_mm`、`rainfall_range`、`rainfall_dry_inferred`、`inundation_area_km2`、`inundation_center`。

## GET /data/stations.json

氣象署 O-A0002-001 雨量站（桃園市）。未設定 `CWA_API_KEY` 或抓取失敗時：`{"enabled":false,"reason":"...","stations":[],"updated_at":"..."}`。

```bash
curl -s "$BASE/data/stations.json"
```

啟用時欄位：`enabled:true`、`county`、`station_count`、`latest_obs_time`、`negative_code_values`、`unrecognized_elements`、`updated_at`、`stations[]`（`id`、`name`、`district`、`lat`、`lng`、`altitude_m`、`obs_time`、`rain{now,past10min,past1hr,past3hr,past6hr,past12hr,past24hr,...}`，實際鍵以檔案為準）。

## GET /data/road_sensors.json

桃園市政府資料開放平台路面淹水感測器。失敗時 `enabled:false`＋`reason`＋`sensors:[]`。

```bash
curl -s "$BASE/data/road_sensors.json"
```

啟用時欄位：`enabled:true`、`alert_height`（預設 15，來源未標示單位）、`count`、`alert_count`、`skipped_invalid`、`null_height`、`latest_data_time`、`updated_at`、`sensors[]`（`id`、`name`、`address`、`lat`、`lng`、`height`、`data_time`、`district`、`alert`）。

## GET /data/rainfall_h{h}.geojson、/data/inundation_h{h}.geojson

雨量 `h`=1..24（累積延時）、淹水 `h`=0..6（0=目前即時，1~6=預測）。GeoJSON FeatureCollection，座標 WGS84。該延時抓取/處理失敗時檔案不存在（404），先查 `district_status.json` 的 `rainfall_hours`／`inundation_hours` 的 `available` 再抓。

```bash
curl -s "$BASE/data/rainfall_h1.geojson" -o rainfall_h1.geojson
curl -s "$BASE/data/inundation_h0.geojson" -o inundation_h0.geojson
```

## ETL 介面（本機/CI）/ ETL interface

```bash
pip install -r requirements.txt
python src/main.py            # full：WRA 雨量/淹水 + 測站 + 感測器 -> data/latest/
ETL_MODE=fast python src/main.py   # 只更新測站 + 感測器（需已有 district_status.json，否則自動 full）
```

| 環境變數 | 預設 | 說明 |
|---|---|---|
| `CWA_API_KEY` | （無） | 氣象署授權碼；未設定則測站停用。只放 secret／環境變數，勿寫入檔案 |
| `INUNDATION_PARAMS` | `{"region":"taoyuan"}` | 淹水 API 固定參數（JSON；`forecastHours` 由程式帶入） |
| `ETL_MODE` | `full` | `fast` 只更新測站＋感測器 |
| `ROAD_SENSOR_ALERT_HEIGHT` | `15` | 路面感測器示警門檻（來源未標示單位） |

上游來源（ETL 內部使用，Agent 一般不需直接呼叫）：水利署 `https://iot.wra.gov.tw/rasterMap/precipitation`（`cumulativeHours` 1~24）、`https://iot.wra.gov.tw/rasterMap/inundation`（`region`、`forecastHours` 0~6）、氣象署 O-A0002-001（需授權碼）、桃園市開放資料路面感測器（無需授權碼）。直接呼叫上游前請確認其使用條款與頻率限制。

## 更新頻率現況 / Update cadence (as inventoried)

`.github/workflows/update.yml` 目前 cron 為 `0 */8 * * *` 與 `30 */8 * * *`（UTC，每 8 小時兩次），且 `ETL_MODE` 判斷式使排程觸發皆為 `fast`：雨量/淹水沿用快取的上次完整結果，測站/感測器才更新；push（`src/**`、`web/**` 等路徑）與手動觸發為 `full`。README 描述的 30 分/5 分鐘週期與現行 workflow 不一致。**判斷新鮮度一律看檔案內的 `updated_at`／`window_end`／`latest_obs_time`／`latest_data_time`。**
The README's 30/5-minute cadence does not match the current workflow; always judge freshness from the timestamps inside the files.

## 安全與限制 / Security & limitations

- 唯讀靜態檔案、無登入、無寫入介面；不要嘗試 POST/PUT/DELETE。
- `CWA_API_KEY` 不會寫入輸出檔、日誌或前端（程式有 redact）；Agent 不得索取或外洩授權碼。
- 雨量級距、淹水判讀、警戒門檻的假設與不確定性見 README「已知限制」；本站非官方警戒或預警，防災決策以官方發布為準。
- Read-only static files; no write interface. Not an official warning service.
