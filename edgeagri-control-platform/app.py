#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import json
import mimetypes
import sqlite3
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATE_FILE = BASE_DIR / "templates" / "index.html"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "command_center.db"
CONFIG_PATH = BASE_DIR / "config.json"
YOLO_ENV_PYTHON = Path("D:/yolo_env/Scripts/python.exe")
LOCAL_YOLO_SCRIPT = BASE_DIR / "local_yolo_predict.py"
LOCAL_YOLO_UPLOAD_DIR = DATA_DIR / "local_yolo_uploads"

DEFAULT_CONFIG = {
    "edge_url": "http://192.168.214.252:8080",
    "poll_interval_seconds": 3.0,
    "request_timeout_seconds": 4.0,
    "k210_port": "COM4",
    "k210_baudrate": 115200,
    "k210_gesture_control": False,
}

EDGE_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

runtime_lock = threading.Lock()
runtime_state: dict[str, Any] = {
    "latest": None,
    "online": False,
    "last_error": "",
    "last_update": "",
}
sync_state: dict[str, Any] = {
    "running": False,
    "last_started": "",
    "last_finished": "",
    "last_error": "",
    "last_imported": 0,
    "last_scanned": 0,
    "total_imported": 0,
    "last_reason": "等待首次同步",
}
k210_state: dict[str, Any] = {
    "connected": False,
    "port": "",
    "baudrate": 0,
    "last_gesture": "",
    "last_confidence": 0.0,
    "last_raw": "",
    "last_update": "",
    "last_error": "等待K210串口",
    "gesture_control": False,
    "action_log": [],
}


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def load_config() -> dict[str, Any]:
    if CONFIG_PATH.exists():
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            return {**DEFAULT_CONFIG, **data}
        except Exception:
            pass
    save_config(DEFAULT_CONFIG)
    return dict(DEFAULT_CONFIG)


def save_config(config: dict[str, Any]) -> None:
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def edge_base_url() -> str:
    return str(load_config()["edge_url"]).rstrip("/")


def request_timeout() -> float:
    return float(load_config().get("request_timeout_seconds", 4.0))


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS telemetry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT UNIQUE,
                temp REAL,
                humi REAL,
                soil_percent REAL,
                light_value REAL,
                gas_adc REAL,
                rain_status INTEGER,
                rain_percent REAL,
                fan_state INTEGER,
                light_state INTEGER,
                pump_state INTEGER,
                buzzer_state INTEGER,
                network_online INTEGER,
                control_cycle_ms REAL,
                risk_score REAL,
                risk_level TEXT,
                dominant_problem TEXT,
                raw_json TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS vision_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT,
                frame_id INTEGER UNIQUE,
                risk_score REAL,
                risk_level TEXT,
                dominant_problem TEXT,
                disease_count INTEGER,
                pest_count INTEGER,
                detections_json TEXT,
                suggestions_json TEXT,
                model TEXT
            )
            """
        )
        conn.commit()


def edge_request(path: str, method: str = "GET", payload: dict[str, Any] | None = None, stream: bool = False):
    url = edge_base_url() + path
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    timeout = None if stream else request_timeout()
    # 局域网树莓派接口必须直连；避免 Windows/科学上网代理把 192.168.x.x 转成 502。
    return EDGE_OPENER.open(req, timeout=timeout)


def parse_k210_line(line: str) -> tuple[str, float]:
    raw = line.strip()
    if not raw:
        return "", 0.0
    if raw.startswith("{"):
        try:
            data = json.loads(raw)
            return str(data.get("gesture") or data.get("label") or "").upper(), float(data.get("confidence") or 0)
        except Exception:
            pass
    normalized = raw.replace("GESTURE:", "").replace("gesture:", "").replace("=", ",")
    parts = [part.strip() for part in normalized.split(",") if part.strip()]
    gesture = parts[0].upper() if parts else raw.upper()
    confidence = 0.0
    for part in parts[1:]:
        try:
            confidence = float(part)
            break
        except ValueError:
            continue
    return gesture, confidence


def gesture_action(gesture: str) -> tuple[str, dict[str, Any] | None]:
    mapping = {
        "OPEN": ("water_pump", "FORCE_ON", "张开手掌：开启灌溉水泵"),
        "PALM": ("water_pump", "FORCE_ON", "张开手掌：开启灌溉水泵"),
        "FIST": ("water_pump", "AUTO", "握拳：水泵恢复自动"),
        "V": ("light_strip", "FORCE_ON", "V手势：开启补光灯"),
        "TWO": ("light_strip", "FORCE_ON", "V手势：开启补光灯"),
        "OK": ("fan", "FORCE_ON", "OK手势：开启通风风扇"),
        "STOP": ("fan", "AUTO", "停止手势：风扇恢复自动"),
    }
    item = mapping.get(gesture.upper())
    if not item:
        return "仅记录手势，不执行联动", None
    actuator, mode, message = item
    return message, {"actuator": actuator, "mode": mode}


def apply_k210_gesture(gesture: str, confidence: float, raw: str) -> None:
    config = load_config()
    action_text, payload = gesture_action(gesture)
    log_item = {
        "timestamp": now_iso(),
        "gesture": gesture,
        "confidence": confidence,
        "raw": raw,
        "action": action_text,
        "executed": False,
    }
    if payload and config.get("k210_gesture_control"):
        try:
            with edge_request("/api/control", method="POST", payload=payload) as resp:
                read_json_response(resp)
            log_item["executed"] = True
        except Exception as exc:
            log_item["action"] = f"{action_text}，但边缘控制失败：{exc}"
    with runtime_lock:
        k210_state.update(
            {
                "connected": True,
                "port": config.get("k210_port", "COM4"),
                "baudrate": int(config.get("k210_baudrate", 115200)),
                "last_gesture": gesture,
                "last_confidence": confidence,
                "last_raw": raw,
                "last_update": now_iso(),
                "last_error": "",
                "gesture_control": bool(config.get("k210_gesture_control")),
            }
        )
        k210_state["action_log"] = ([log_item] + list(k210_state.get("action_log") or []))[:30]


def k210_loop() -> None:
    while True:
        config = load_config()
        port = str(config.get("k210_port") or "COM4")
        baudrate = int(config.get("k210_baudrate") or 115200)
        try:
            import serial
            with serial.Serial(port, baudrate, timeout=1) as ser:
                with runtime_lock:
                    k210_state.update(
                        {
                            "connected": True,
                            "port": port,
                            "baudrate": baudrate,
                            "last_error": "",
                            "gesture_control": bool(config.get("k210_gesture_control")),
                        }
                    )
                while True:
                    line = ser.readline().decode("utf-8", errors="ignore").strip()
                    if not line:
                        continue
                    gesture, confidence = parse_k210_line(line)
                    if gesture:
                        apply_k210_gesture(gesture, confidence, line)
        except Exception as exc:
            with runtime_lock:
                k210_state.update(
                    {
                        "connected": False,
                        "port": port,
                        "baudrate": baudrate,
                        "last_error": str(exc),
                        "gesture_control": bool(config.get("k210_gesture_control")),
                    }
                )
            time.sleep(2.0)


def read_json_response(resp) -> Any:
    return json.loads(resp.read().decode("utf-8"))


def save_telemetry(payload: dict[str, Any]) -> bool:
    timestamp = payload.get("timestamp") or now_iso()
    vision = payload.get("vision") or {}
    actuators = payload.get("actuators") or {}

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO telemetry (
                timestamp, temp, humi, soil_percent, light_value, gas_adc,
                rain_status, rain_percent, fan_state, light_state, pump_state, buzzer_state,
                network_online, control_cycle_ms, risk_score, risk_level, dominant_problem, raw_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                timestamp,
                payload.get("temp"),
                payload.get("humi"),
                payload.get("soil_percent"),
                payload.get("light_value"),
                payload.get("gas_adc"),
                payload.get("rain_status"),
                payload.get("rain_percent"),
                int(bool(actuators.get("fan"))),
                int(bool(actuators.get("light_strip"))),
                int(bool(actuators.get("water_pump"))),
                int(bool(actuators.get("buzzer"))),
                int(bool(payload.get("network_online"))),
                payload.get("control_cycle_ms"),
                vision.get("risk_score"),
                vision.get("risk_level"),
                vision.get("dominant_problem"),
                json.dumps(payload, ensure_ascii=False),
            ),
        )
        inserted = cursor.rowcount > 0

        frame_id = int(vision.get("frame_id") or 0)
        should_store_event = (
            vision.get("status") == "ok"
            and frame_id > 0
            and (
                int(vision.get("disease_count") or 0) > 0
                or int(vision.get("pest_count") or 0) > 0
                or int(vision.get("risk_score") or 0) >= 40
            )
        )
        if should_store_event:
            conn.execute(
                """
                INSERT OR IGNORE INTO vision_events (
                    created_at, frame_id, risk_score, risk_level, dominant_problem,
                    disease_count, pest_count, detections_json, suggestions_json, model
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now_iso(),
                    frame_id,
                    vision.get("risk_score"),
                    vision.get("risk_level"),
                    vision.get("dominant_problem"),
                    vision.get("disease_count"),
                    vision.get("pest_count"),
                    json.dumps(vision.get("detections") or [], ensure_ascii=False),
                    json.dumps(vision.get("suggestions") or [], ensure_ascii=False),
                    vision.get("model"),
                ),
            )
        conn.commit()
        return inserted


def collect_once() -> dict[str, Any]:
    try:
        with edge_request("/api/status") as resp:
            payload = read_json_response(resp)
        save_telemetry(payload)
        was_offline = False
        with runtime_lock:
            was_offline = not bool(runtime_state.get("online"))
            runtime_state.update(
                {"latest": payload, "online": True, "last_error": "", "last_update": now_iso()}
            )
        if was_offline:
            start_sync_worker("网络恢复自动补传")
        return payload
    except Exception as exc:
        with runtime_lock:
            runtime_state.update({"online": False, "last_error": str(exc), "last_update": now_iso()})
        raise


def sync_from_edge_history(limit: int = 2000, reason: str = "手动补传") -> dict[str, Any]:
    started = now_iso()
    with runtime_lock:
        if sync_state.get("running"):
            return {"ok": False, "message": "补传任务正在运行", **sync_state}
        sync_state.update(
            {
                "running": True,
                "last_started": started,
                "last_error": "",
                "last_imported": 0,
                "last_scanned": 0,
                "last_reason": reason,
            }
        )

    imported = 0
    scanned = 0
    try:
        with edge_request(f"/api/history?limit={max(20, min(int(limit), 5000))}") as resp:
            payload = read_json_response(resp)
        items = payload.get("items", []) if isinstance(payload, dict) else []
        for item in items:
            scanned += 1
            if save_telemetry(item):
                imported += 1
        with runtime_lock:
            sync_state.update(
                {
                    "running": False,
                    "last_finished": now_iso(),
                    "last_error": "",
                    "last_imported": imported,
                    "last_scanned": scanned,
                    "total_imported": int(sync_state.get("total_imported") or 0) + imported,
                    "last_reason": reason,
                }
            )
            return {"ok": True, **sync_state}
    except Exception as exc:
        with runtime_lock:
            sync_state.update(
                {
                    "running": False,
                    "last_finished": now_iso(),
                    "last_error": str(exc),
                    "last_imported": imported,
                    "last_scanned": scanned,
                    "last_reason": reason,
                }
            )
            return {"ok": False, **sync_state}


def start_sync_worker(reason: str = "后台补传") -> None:
    with runtime_lock:
        if sync_state.get("running"):
            return
    threading.Thread(target=sync_from_edge_history, kwargs={"reason": reason}, daemon=True).start()


def collector_loop() -> None:
    while True:
        config = load_config()
        try:
            collect_once()
        except Exception:
            pass
        time.sleep(float(config.get("poll_interval_seconds", 3.0)))


def local_history(limit: int, keyword: str = "", start: str = "", end: str = "") -> list[dict[str, Any]]:
    where: list[str] = []
    params: list[Any] = []
    if start:
        where.append("timestamp >= ?")
        params.append(start)
    if end:
        where.append("timestamp <= ?")
        params.append(end)
    if keyword:
        like = f"%{keyword}%"
        where.append("(timestamp LIKE ? OR risk_level LIKE ? OR dominant_problem LIKE ? OR raw_json LIKE ?)")
        params.extend([like, like, like, like])
    clause = " WHERE " + " AND ".join(where) if where else ""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(f"SELECT * FROM telemetry{clause} ORDER BY id DESC LIMIT ?", (*params, limit)).fetchall()
    return [dict(row) for row in reversed(rows)]


def local_history_stats() -> dict[str, Any]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            """
            SELECT COUNT(*) AS total,
                   MIN(timestamp) AS first_time,
                   MAX(timestamp) AS last_time,
                   SUM(CASE WHEN network_online = 0 THEN 1 ELSE 0 END) AS edge_offline_rows
            FROM telemetry
            """
        ).fetchone()
    return dict(row) if row else {"total": 0, "first_time": "", "last_time": "", "edge_offline_rows": 0}


def local_events(limit: int) -> list[dict[str, Any]]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM vision_events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]


class CommandCenterHandler(BaseHTTPRequestHandler):
    server_version = "EdgeAgriCommandCenter/1.0"

    def log_message(self, format: str, *args) -> None:
        print(f"[HTTP] {self.address_string()} - " + format % args)

    def send_json(self, payload: Any, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_bytes(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_body_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def read_body_bytes(self, limit_mb: int = 20) -> bytes:
        length = int(self.headers.get("Content-Length", "0"))
        limit = limit_mb * 1024 * 1024
        if length <= 0:
            return b""
        if length > limit:
            raise ValueError(f"file too large, max {limit_mb}MB")
        return self.rfile.read(length)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path in {"/", "/index.html"}:
            self.send_bytes(TEMPLATE_FILE.read_bytes(), "text/html; charset=utf-8")
            return

        if path.startswith("/static/"):
            file_path = (STATIC_DIR / path.removeprefix("/static/")).resolve()
            if STATIC_DIR.resolve() in file_path.parents and file_path.exists():
                content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
                self.send_bytes(file_path.read_bytes(), content_type)
            else:
                self.send_json({"error": "not found"}, 404)
            return

        if path == "/api/settings":
            with runtime_lock:
                runtime = dict(runtime_state)
                sync = dict(sync_state)
                k210 = dict(k210_state)
            self.send_json({"config": load_config(), "runtime": runtime, "sync": sync, "k210": k210})
            return

        if path == "/api/edge/status":
            try:
                self.send_json({"ok": True, "data": collect_once()})
            except Exception as exc:
                with runtime_lock:
                    latest = runtime_state.get("latest")
                self.send_json({"ok": False, "message": str(exc), "cached": latest}, 502)
            return

        if path == "/api/local/history":
            limit = max(20, min(int(qs.get("limit", ["300"])[0]), 2000))
            keyword = qs.get("q", [""])[0].strip()
            start = qs.get("start", [""])[0].strip()
            end = qs.get("end", [""])[0].strip()
            self.send_json(
                {
                    "ok": True,
                    "source": "local",
                    "items": local_history(limit, keyword=keyword, start=start, end=end),
                    "stats": local_history_stats(),
                }
            )
            return

        if path == "/api/sync/status":
            with runtime_lock:
                runtime = dict(runtime_state)
                sync = dict(sync_state)
            self.send_json({"ok": True, "runtime": runtime, "sync": sync, "stats": local_history_stats()})
            return

        if path == "/api/k210/status":
            with runtime_lock:
                k210 = dict(k210_state)
            self.send_json({"ok": True, "k210": k210})
            return

        if path == "/api/edge/history":
            limit = max(20, min(int(qs.get("limit", ["200"])[0]), 1000))
            try:
                with edge_request(f"/api/history?limit={limit}") as resp:
                    payload = read_json_response(resp)
                self.send_json({"ok": True, "source": "edge", "items": payload.get("items", [])})
            except Exception:
                self.send_json({"ok": True, "source": "local", "items": local_history(limit)})
            return

        if path == "/api/local/vision-events":
            limit = max(10, min(int(qs.get("limit", ["80"])[0]), 300))
            self.send_json({"ok": True, "items": local_events(limit)})
            return

        if path == "/api/edge/vision":
            try:
                with edge_request("/api/vision") as resp:
                    self.send_json({"ok": True, "data": read_json_response(resp)})
            except Exception as exc:
                self.send_json({"ok": False, "message": str(exc)}, 502)
            return

        if path == "/api/vision/latest-image":
            try:
                with edge_request("/api/vision/latest-image") as resp:
                    self.send_bytes(resp.read(), resp.headers.get("Content-Type", "image/jpeg"))
            except Exception as exc:
                self.send_json({"ok": False, "message": str(exc)}, 502)
            return

        if path == "/api/vision/stream":
            self.proxy_stream()
            return

        self.send_json({"error": "not found"}, 404)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/settings":
            data = self.read_body_json()
            config = load_config()
            if data.get("edge_url"):
                config["edge_url"] = str(data["edge_url"]).rstrip("/")
            if data.get("poll_interval_seconds"):
                config["poll_interval_seconds"] = max(1.0, float(data["poll_interval_seconds"]))
            if data.get("k210_port"):
                config["k210_port"] = str(data["k210_port"]).strip()
            if data.get("k210_baudrate"):
                config["k210_baudrate"] = int(data["k210_baudrate"])
            if "k210_gesture_control" in data:
                config["k210_gesture_control"] = bool(data["k210_gesture_control"])
            save_config(config)
            self.send_json({"ok": True, "config": config})
            return

        if path == "/api/k210/mock":
            data = self.read_body_json()
            gesture = str(data.get("gesture") or "OPEN").upper()
            confidence = float(data.get("confidence") or 0.95)
            apply_k210_gesture(gesture, confidence, f"MOCK:{gesture},{confidence}")
            with runtime_lock:
                k210 = dict(k210_state)
            self.send_json({"ok": True, "k210": k210})
            return

        if path == "/api/sync/run":
            data = self.read_body_json()
            limit = max(20, min(int(data.get("limit") or 2000), 5000))
            result = sync_from_edge_history(limit=limit, reason="手动补传")
            self.send_json(result, 200 if result.get("ok") else 502)
            return

        if path == "/api/edge/control":
            data = self.read_body_json()
            payload = {"actuator": data.get("actuator"), "mode": data.get("mode") or data.get("action")}
            try:
                with edge_request("/api/control", method="POST", payload=payload) as resp:
                    content_type = resp.headers.get("Content-Type", "application/json; charset=utf-8")
                    self.send_bytes(resp.read(), content_type, resp.status)
            except urllib.error.HTTPError as exc:
                self.send_bytes(exc.read(), exc.headers.get("Content-Type", "application/json; charset=utf-8"), exc.code)
            except Exception as exc:
                self.send_json({"ok": False, "message": str(exc)}, 502)
            return

        if path == "/api/local/yolo-detect":
            try:
                body = self.read_body_bytes(limit_mb=20)
                if not body:
                    self.send_json({"ok": False, "message": "empty image"}, 400)
                    return

                LOCAL_YOLO_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
                content_type = self.headers.get("Content-Type", "image/jpeg").split(";")[0].strip()
                ext = mimetypes.guess_extension(content_type) or ".jpg"
                if ext not in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
                    ext = ".jpg"
                image_path = LOCAL_YOLO_UPLOAD_DIR / f"leaf_{int(time.time() * 1000)}{ext}"
                image_path.write_bytes(body)

                python_exe = YOLO_ENV_PYTHON if YOLO_ENV_PYTHON.exists() else Path("python")
                proc = subprocess.run(
                    [str(python_exe), str(LOCAL_YOLO_SCRIPT), str(image_path)],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    timeout=90,
                )
                if proc.returncode != 0:
                    self.send_json({"ok": False, "message": proc.stderr.strip() or proc.stdout.strip()}, 500)
                    return
                self.send_json(json.loads(proc.stdout))
            except Exception as exc:
                self.send_json({"ok": False, "message": str(exc)}, 500)
            return

        self.send_json({"error": "not found"}, 404)

    def proxy_stream(self) -> None:
        try:
            resp = edge_request("/api/vision/stream", stream=True)
            self.send_response(200)
            self.send_header(
                "Content-Type",
                resp.headers.get("Content-Type", "multipart/x-mixed-replace; boundary=edgeagri-yolo-frame"),
            )
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            while True:
                chunk = resp.read(8192)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return
        except Exception as exc:
            try:
                self.send_json({"ok": False, "message": str(exc)}, 502)
            except Exception:
                pass


def main() -> None:
    init_db()
    threading.Thread(target=collector_loop, daemon=True).start()
    threading.Thread(target=k210_loop, daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", 8090), CommandCenterHandler)
    print("=" * 72)
    print("EdgeAgri 云边协同总控平台已启动")
    print("浏览器打开: http://127.0.0.1:8090")
    print("按 Ctrl+C 停止")
    print("=" * 72)
    server.serve_forever()


if __name__ == "__main__":
    main()
