#!/usr/bin/env python3
"""Telegram query/push example for taoyuan-water-monitor.

Standard library only. Reads the deployed static JSON (district status,
rain gauges, road inundation sensors); there is no backend server.
The bot token is read from the environment and never stored in this
repository. Only chat IDs in TELEGRAM_ALLOWED_CHAT_IDS may query or
subscribe. Not an official warning service.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

BASE = os.environ.get(
    "WATER_MONITOR_BASE",
    "https://thorughbred78ai-svg.github.io/taoyuan-water-monitor",
).rstrip("/")
STATE_PATH = Path(os.environ.get("TELEGRAM_STATE_PATH", "telegram_subscriptions.json"))
PUSH_INTERVAL_SECS = int(os.environ.get("TELEGRAM_PUSH_INTERVAL_SECS", "1800"))
MAX_MESSAGE = 3900
ERROR_HINT = (f"請確認資料站 data/ 已部署且可連線（{BASE}；404 表示資料檔尚未產生），"
              "並檢查檔案內 updated_at 是否新鮮。")
PUSH_TITLE = "🔔 桃園水情警戒"

HELP = """桃園即時水情查詢 / Taoyuan water monitor
/status - 13 區彙總與更新時間
/district [區名] - 各區雨量／淹水（例：/district 中壢區）
/stations [站名或區名] - 氣象署雨量站
/sensors - 路面淹水感測器（警戒優先）
/subscribe [區名或關鍵字] - 訂閱警戒推播（新警戒才推，不補推）
/unsubscribe、/subscriptions - 取消／查看訂閱
/id - 顯示 chat id（設定白名單用）
也可直接輸入：水情、感測器
本站為自動彙整參考資訊，非官方警戒或預警；防災以官方發布為準。"""


def allowed_chat_ids() -> set[str]:
    raw = os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", "")
    return {part.strip() for part in raw.split(",") if part.strip()}


def is_authorized(chat_id: Any) -> bool:
    return str(chat_id) in allowed_chat_ids()


def get_json(path: str) -> Any:
    req = urllib.request.Request(BASE + path, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def clip(text: str) -> str:
    return text if len(text) <= MAX_MESSAGE else text[: MAX_MESSAGE - 20] + "\n…（已截斷）"


def _rain(district: dict[str, Any], hours: str) -> dict[str, Any]:
    return (district.get("rainfall") or {}).get(hours) or {}


def format_district(d: dict[str, Any]) -> str:
    r1, r24 = _rain(d, "1"), _rain(d, "24")
    inund = (d.get("inundation") or {}).get("0") or {}
    alert = " ⚠️" if (r1.get("alert") or r24.get("alert")) else ""
    parts = [f"{d.get('name', '?')}{alert}"]
    if r1:
        parts.append(f"1h 雨量 {r1.get('mm', r1.get('range', '-'))} mm")
    if r24:
        parts.append(f"24h {r24.get('mm', r24.get('range', '-'))} mm")
    area = inund.get("area_km2", d.get("inundation_area_km2"))
    if area:
        parts.append(f"淹水面積約 {area} km²")
    return "｜".join(parts)


def format_status(data: dict[str, Any]) -> str:
    districts = data.get("districts") or []
    lines = [
        "🌧️ 桃園即時水情彙總",
        f"更新時間 updated_at：{data.get('updated_at', '?')}（UTC）",
        f"淹水資料可用：{data.get('inundation_available', '?')}｜行政區：{len(districts)}",
        "",
    ]
    lines += [format_district(d) for d in districts]
    lines.append("\n非官方警戒或預警；判斷新鮮度請看 updated_at，防災以官方發布為準。")
    return clip("\n".join(lines))


def format_stations(data: dict[str, Any], keyword: str = "", limit: int = 8) -> str:
    if not data.get("enabled"):
        return f"雨量站資料未啟用：{data.get('reason', '來源未設定或抓取失敗')}"
    stations = data.get("stations") or []
    if keyword:
        stations = [s for s in stations
                    if keyword in str(s.get("name", "")) or keyword in str(s.get("district", ""))]
    if not stations:
        return "查無符合雨量站。"
    lines = [f"🌧️ 雨量站（共 {len(stations)} 站，顯示 {min(limit, len(stations))}）"
             f"｜觀測 {data.get('latest_obs_time', '?')}"]
    for s in stations[:limit]:
        rain = s.get("rain") or {}
        lines.append(
            f"{s.get('name', '?')}（{s.get('district', '')}）"
            f"｜1h {rain.get('past1hr', '-')} mm｜24h {rain.get('past24hr', '-')} mm"
        )
    return clip("\n".join(lines))


def format_sensors(data: dict[str, Any], limit: int = 8) -> str:
    if not data.get("enabled"):
        return f"路面感測器資料未啟用：{data.get('reason', '來源抓取失敗')}"
    sensors = sorted(data.get("sensors") or [],
                     key=lambda s: (not s.get("alert"), -(s.get("height") or 0)))
    lines = [f"🚧 路面淹水感測器：共 {data.get('count', len(sensors))}，"
             f"警戒 {data.get('alert_count', 0)}（門檻 {data.get('alert_height', 15)}，來源未標示單位）"
             f"｜最新 {data.get('latest_data_time', '?')}"]
    for s in sensors[:limit]:
        mark = " ⚠️" if s.get("alert") else ""
        lines.append(f"{s.get('name', '?')}{mark}｜{s.get('district', '')} {s.get('address', '')}"
                     f"｜水位 {s.get('height', '-')}｜{s.get('data_time', '')}")
    return clip("\n".join(lines))


def alert_items(status: dict[str, Any], sensors: dict[str, Any],
                keyword: str = "") -> list[dict[str, Any]]:
    """Current alert items; ids are stable per place so pushes de-duplicate."""
    items: list[dict[str, Any]] = []
    for d in status.get("districts") or []:
        name = str(d.get("name") or "")
        r1, r24 = _rain(d, "1"), _rain(d, "24")
        area = ((d.get("inundation") or {}).get("0") or {}).get(
            "area_km2", d.get("inundation_area_km2"))
        if r1.get("alert") or r24.get("alert") or area:
            items.append({"id": f"district:{name}", "title": name,
                          "body": format_district(d)})
    for s in sensors.get("sensors") or []:
        if s.get("alert"):
            items.append({
                "id": f"sensor:{s.get('id') or s.get('name')}",
                "title": str(s.get("name") or ""),
                "body": f"⚠️ {s.get('name', '?')}｜{s.get('district', '')} "
                        f"{s.get('address', '')}｜水位 {s.get('height', '-')} "
                        f"（門檻 {sensors.get('alert_height', 15)}，來源未標示單位）",
            })
    if keyword:
        items = [i for i in items if keyword in i["title"] or keyword in i["body"]]
    return items


def fetch_items(keyword: str = "") -> list[dict[str, Any]]:
    status = get_json("/data/district_status.json")
    try:
        sensors = get_json("/data/road_sensors.json")
    except Exception:
        sensors = {"enabled": False, "sensors": []}
    return alert_items(status, sensors, keyword)


def format_items(items: list[dict[str, Any]], heading: str, limit: int = 8) -> str:
    body = "\n".join(i["body"] for i in items[:limit])
    return clip(f"{heading}（{len(items)} 項）\n{body}\n非官方警戒或預警，以官方發布為準。")


def load_state() -> dict[str, Any]:
    if not STATE_PATH.exists():
        return {"subscriptions": {}}
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"subscriptions": {}}
    if not isinstance(data.get("subscriptions"), dict):
        data["subscriptions"] = {}
    return data


def save_state(state: dict[str, Any]) -> None:
    tmp = STATE_PATH.with_suffix(STATE_PATH.suffix + ".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_PATH)


def subscribe(chat_id: Any, keyword: str, state: dict[str, Any]) -> str:
    items = fetch_items(keyword)
    state["subscriptions"][str(chat_id)] = {
        "keyword": keyword,
        "seen_ids": [str(i["id"]) for i in items],
    }
    save_state(state)
    return (f"已訂閱「{keyword or '全部'}」警戒推播"
            f"（目前 {len(items)} 項警戒作為基準，不補推；新出現警戒才推）。")


def new_push_messages(state: dict[str, Any]) -> list[tuple[str, str]]:
    """Return (chat_id, text) for newly appearing items; updates state."""
    messages: list[tuple[str, str]] = []
    changed = False
    for chat_id, sub in list(state.get("subscriptions", {}).items()):
        keyword = str(sub.get("keyword") or "")
        items = fetch_items(keyword)
        seen = set(sub.get("seen_ids") or [])
        fresh = [i for i in items if str(i["id"]) not in seen]
        if fresh:
            messages.append((chat_id, format_items(
                fresh, f"{PUSH_TITLE}（{keyword or '全部'}）")))
        sub["seen_ids"] = [str(i["id"]) for i in items]
        changed = True
    if changed:
        save_state(state)
    return messages


def handle_command(command: str, arg: str) -> str | None:
    if command == "/status":
        return format_status(get_json("/data/district_status.json"))
    if command == "/district":
        data = get_json("/data/district_status.json")
        districts = data.get("districts") or []
        if arg:
            districts = [d for d in districts if arg in str(d.get("name", ""))]
            if not districts:
                return f"查無行政區「{arg}」（桃園共 13 區，例：中壢區）。"
        lines = [f"📍 各區水情｜updated_at {data.get('updated_at', '?')}（UTC）"]
        lines += [format_district(d) for d in districts]
        return clip("\n".join(lines))
    if command == "/stations":
        return format_stations(get_json("/data/stations.json"), arg)
    if command == "/sensors":
        return format_sensors(get_json("/data/road_sensors.json"))
    return None


ALIASES = {"水情": "/status", "感測器": "/sensors", "雨量站": "/stations"}


def handle_text(chat_id: Any, text: str, state: dict[str, Any]) -> str:
    text = (text or "").strip()
    if text in {"/id", "id"}:
        return f"chat id: {chat_id}\n請將此值加入 TELEGRAM_ALLOWED_CHAT_IDS 後重新啟動。"
    if not is_authorized(chat_id):
        return "未授權的 chat。請先傳 /id，並由管理者加入白名單。"
    if text in ALIASES:
        text = ALIASES[text]
    parts = text.split(maxsplit=1)
    command = parts[0].split("@", 1)[0].lower() if parts else ""
    arg = parts[1].strip() if len(parts) > 1 else ""
    try:
        if command in {"/start", "/help"}:
            return HELP
        if command == "/subscribe":
            return subscribe(chat_id, arg, state)
        if command == "/unsubscribe":
            existed = state["subscriptions"].pop(str(chat_id), None) is not None
            save_state(state)
            return "已取消訂閱。" if existed else "目前沒有訂閱。"
        if command == "/subscriptions":
            sub = state["subscriptions"].get(str(chat_id))
            return f"目前訂閱：{sub.get('keyword') or '全部'}" if sub else "目前沒有訂閱。"
        result = handle_command(command, arg)
        if result is not None:
            return result
    except Exception as exc:  # keep bot alive; never echo token-bearing URLs
        return f"查詢失敗：{type(exc).__name__}。{ERROR_HINT}"
    return HELP


class Telegram:
    def __init__(self, token: str):
        self.base = f"https://api.telegram.org/bot{token}"

    def call(self, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        req = urllib.request.Request(
            f"{self.base}/{method}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=40) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def send(self, chat_id: Any, text: str) -> None:
        self.call("sendMessage", {"chat_id": chat_id, "text": clip(text),
                                  "disable_web_page_preview": True})


def run_bot() -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        print("TELEGRAM_BOT_TOKEN is required", file=sys.stderr)
        return 2
    if not allowed_chat_ids():
        print("TELEGRAM_ALLOWED_CHAT_IDS is empty; only /id will answer", file=sys.stderr)
    tg = Telegram(token)
    state = load_state()
    offset = 0
    next_push = time.monotonic() + PUSH_INTERVAL_SECS
    while True:
        try:
            data = tg.call("getUpdates", {"offset": offset, "timeout": 5})
            for update in data.get("result", []):
                offset = max(offset, int(update.get("update_id", 0)) + 1)
                message = update.get("message") or {}
                chat_id = (message.get("chat") or {}).get("id")
                if chat_id is not None and message.get("text"):
                    tg.send(chat_id, handle_text(chat_id, message["text"], state))
            if time.monotonic() >= next_push:
                for chat_id, text in new_push_messages(state):
                    if is_authorized(chat_id):
                        tg.send(chat_id, text)
                next_push = time.monotonic() + PUSH_INTERVAL_SECS
        except KeyboardInterrupt:
            return 0
        except Exception as exc:
            print(f"polling error: {type(exc).__name__}", file=sys.stderr)
            time.sleep(5)


def self_test() -> int:
    os.environ["TELEGRAM_ALLOWED_CHAT_IDS"] = "123"
    state: dict[str, Any] = {"subscriptions": {}}
    assert "未授權" in handle_text(999, "/status", state)
    assert "123" in handle_text(123, "/id", state)
    status = {"updated_at": "2026-12-25T00:00:00Z", "districts": [{
        "name": "中壢區",
        "rainfall": {"1": {"mm": 20, "alert": True}, "24": {"mm": 80}},
        "inundation": {"0": {"area_km2": 0.5}},
    }, {"name": "桃園區", "rainfall": {"1": {"mm": 0}}}]}
    assert "中壢區" in format_status(status) and "⚠️" in format_status(status)
    items = alert_items(status, {"alert_height": 15, "sensors": [
        {"id": "s1", "name": "示範路感測器", "district": "中壢區",
         "height": 20, "alert": True}]}, "中壢")
    assert {i["id"] for i in items} == {"district:中壢區", "sensor:s1"}
    print("self-test ok")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="offline logic test")
    parser.add_argument("--dry-run", action="store_true",
                        help="query the static data site and print, no Telegram")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.dry_run:
        try:
            print(format_status(get_json("/data/district_status.json")))
        except Exception as exc:
            print(f"dry-run 失敗：{type(exc).__name__}。{ERROR_HINT}", file=sys.stderr)
            return 1
        return 0
    return run_bot()


if __name__ == "__main__":
    raise SystemExit(main())
