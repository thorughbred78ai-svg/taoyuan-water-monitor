# MCP 整合說明 / MCP Integration — taoyuan-water-monitor

**本專案未內建 MCP server**，也沒有後端 API 可供 MCP 直接呼叫；對外介面是 GitHub Pages 上的靜態 JSON/GeoJSON。以下為建議的 tool 映射與自行包裝靜態檔案的範例；範例未隨專案發布、未經專案測試，採用前請自行驗證。
**This project does not ship a built-in MCP server** (and has no backend API). Below is a suggested tool mapping and an example wrapper over the static data files; the example is not shipped or tested with this project.

## 建議 tool 映射 / Suggested tool mapping

全部唯讀；無寫入 tool（本專案無寫入介面）。

| 建議 tool | 對應靜態檔案 | 類型 | 說明 |
|---|---|---|---|
| `taoyuan_district_status` | `GET /data/district_status.json` | 唯讀 | 13 區雨量/淹水彙整；回傳時須附 `updated_at` |
| `taoyuan_rain_stations` | `GET /data/stations.json` | 唯讀 | 氣象署雨量站；`enabled:false` 表示未設授權碼或抓取失敗 |
| `taoyuan_road_sensors` | `GET /data/road_sensors.json` | 唯讀 | 路面淹水感測器與示警數 |
| `taoyuan_rainfall_geojson(hours)` | `GET /data/rainfall_h{hours}.geojson` | 唯讀 | `hours` 限整數 1~24；404 = 該延時無資料 |
| `taoyuan_inundation_geojson(hours)` | `GET /data/inundation_h{hours}.geojson` | 唯讀 | `hours` 限整數 0~6；404 = 該延時無資料 |

注意：資料新鮮度以檔案內時間戳為準（現行排程見 [docs/API.md](../docs/API.md)）；tool 回傳應保留 `updated_at` 等欄位，不要只回數值。本站非官方警戒或預警。

## HTTP-to-MCP wrapper 範例 / Example wrapper

以 Python 官方 MCP SDK（`mcp` 套件，FastMCP）包裝靜態檔案的最小範例（需自行安裝 `mcp`、`httpx`）。`BASE` 固定為部署網站，避免任意 URL（SSRF）；延時參數做範圍驗證。

```python
# taoyuan_water_monitor_mcp_wrapper.py — example only, not shipped with this project
import httpx
from mcp.server.fastmcp import FastMCP

BASE = "https://thorughbred78ai-svg.github.io/taoyuan-water-monitor"
mcp = FastMCP("taoyuan-water-monitor")

def _get(path: str) -> dict:
    r = httpx.get(f"{BASE}{path}", timeout=15)
    if r.status_code == 404:
        return {"error": "not available", "path": path}
    r.raise_for_status()
    return r.json()

@mcp.tool()
def taoyuan_district_status() -> dict:
    """Taoyuan 13-district rainfall/inundation summary. Check updated_at for freshness.
    Unofficial reference data, not an official warning."""
    return _get("/data/district_status.json")

@mcp.tool()
def taoyuan_rain_stations() -> dict:
    """CWA rain-gauge stations in Taoyuan (enabled=false if no API key configured)."""
    return _get("/data/stations.json")

@mcp.tool()
def taoyuan_road_sensors() -> dict:
    """Taoyuan road flood sensors with alert flags."""
    return _get("/data/road_sensors.json")

@mcp.tool()
def taoyuan_rainfall_geojson(hours: int) -> dict:
    """Rainfall grid GeoJSON for cumulative hours 1-24."""
    if not 1 <= hours <= 24:
        return {"error": "hours must be 1-24"}
    return _get(f"/data/rainfall_h{hours}.geojson")

@mcp.tool()
def taoyuan_inundation_geojson(hours: int) -> dict:
    """Inundation GeoJSON; hours 0=current, 1-6=forecast."""
    if not 0 <= hours <= 6:
        return {"error": "hours must be 0-6"}
    return _get(f"/data/inundation_h{hours}.geojson")

if __name__ == "__main__":
    mcp.run()
```

MCP client 設定範例（依各 client 格式調整）：

```json
{
  "mcpServers": {
    "taoyuan-water-monitor": {
      "command": "python3",
      "args": ["/path/to/taoyuan_water_monitor_mcp_wrapper.py"]
    }
  }
}
```

## 安全 / Safety

- 全部唯讀 tool；`BASE` 應固定，不要讓 tool 接受任意 URL。
- GeoJSON 檔案可能較大，client 端注意 context 額度，必要時先讀 `district_status.json` 彙整。
- 不要高頻輪詢靜態檔案；本站非官方警戒或預警，防災決策以官方發布為準。
- Read-only tools only; keep `BASE` fixed and avoid high-frequency polling.
