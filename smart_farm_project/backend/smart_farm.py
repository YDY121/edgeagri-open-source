#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import json
import logging
import os
import socket
import sqlite3
import re
import subprocess
import sys
import threading
import time
import traceback
from dataclasses import dataclass
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from signal import SIGINT, SIGTERM, signal
from typing import Any, Optional
from urllib.parse import parse_qs, urlparse

try:
    import board
    import adafruit_dht
    import paho.mqtt.client as mqtt
    from gpiozero import Button, DigitalOutputDevice, MCP3008
    from plant_vision import PlantVisionConfig, PlantVisionWorker
    try:
        import serial
    except ImportError:
        serial = None
except ImportError as exc:
    raise SystemExit(
        "缺少依赖，请先执行: pip3 install gpiozero adafruit-blinka adafruit-circuitpython-dht paho-mqtt"
    ) from exc


@dataclass(frozen=True)
class SystemConfig:
    # 树莓派端采用 BCM 编号；雨滴 DO 当前接 GPIO12，雨滴 AO 接 MCP3008 CH1。
    dht_pin = board.D16

    gas_do_pin: int = 17
    gas_adc_channel: int = 0
    rain_do_pin: int = 12
    rain_adc_channel: int = 1
    soil_adc_channel: int = 2
    light_do_pin: int = 13
    light_adc_channel: int = 3

    fan_pin: int = 6
    light_strip_pin: int = 27
    water_pump_pin: int = 26
    buzzer_pin: int = 18

    # 继电器通断电平根据实测固定，避免比赛现场更换启动方式后动作反向。
    fan_active_high: bool = True
    light_active_high: bool = True
    pump_active_high: bool = True
    buzzer_active_high: bool = False

    temp_high_on: float = 30.0
    temp_high_off: float = 28.0
    humid_high_on: float = 60.0
    humid_high_off: float = 55.0
    gas_alarm_on: int = 500
    gas_alarm_off: int = 430
    soil_dry_on: float = 30.0
    soil_wet_off: float = 60.0
    light_dark_on: int = 700
    light_bright_off: int = 620

    soil_air_value: int = 922
    soil_water_value: int = 460

    # 控制循环保持轻量运行，视觉识别放入独立线程，不阻塞传感器闭环。
    interactive_setup: bool = False
    loop_interval_seconds: float = 2.0
    dht_cache_seconds: float = 2.0
    watchdog_timeout_seconds: float = 15.0

    http_host: str = "0.0.0.0"
    http_port: int = 8080

    history_limit_default: int = 60
    actuator_log_limit_default: int = 20

    mqtt_broker: str = "localhost"
    mqtt_port: int = 1883
    mqtt_keepalive: int = 60

    # IMX219 画面由视觉线程采集，并通过 HTTP MJPEG 流提供给大屏。
    vision_enabled: bool = True
    vision_model_path: str = "backend/models/plant_disease_yolo.pt"
    vision_fallback_model_path: str = "backend/models/yolov8n.pt"
    vision_interval_seconds: float = 5.0
    vision_inference_size: int = 416
    vision_confidence_threshold: float = 0.35
    vision_stream_fps: float = 2.0
    vision_stream_jpeg_quality: int = 80

    k210_gesture_enabled: bool = True


CONFIG = SystemConfig()

GAS_SAFE = 1
GAS_DANGER = 0
RAIN_DRY = 1
RAIN_WET = 0
ACTUATORS = ("fan", "light_strip", "water_pump", "buzzer")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
DATA_DIR = PROJECT_ROOT / "data"

DB_PATH = DATA_DIR / "sensor_data.db"
CALIB_FILE = DATA_DIR / "calibration.json"
LOG_FILE = DATA_DIR / "system.log"
DASHBOARD_FILE = FRONTEND_DIR / "dashboard.html"
DATA_DIR.mkdir(parents=True, exist_ok=True)


def configure_logging() -> logging.Logger:
    logger = logging.getLogger("smart_farm")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    fmt = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")

    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(fmt)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(fmt)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    logger.propagate = False
    return logger


LOGGER = configure_logging()


def map_value(x: float, in_min: float, in_max: float, out_min: float, out_max: float) -> float:
    if in_max == in_min:
        return out_min
    return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def classify_rain_level(rain_status: int, rain_percent: float) -> tuple[int, str]:
    """融合雨滴数字量和模拟量，输出稳定的雨滴等级。"""
    percent = float(rain_percent or 0.0)
    if rain_status == RAIN_DRY and percent <= 0:
        return 0, "无雨"
    if rain_status == RAIN_WET or percent >= 70:
        return 3, "大雨/大量水滴"
    if percent >= 40:
        return 2, "中雨/明显湿润"
    if percent >= 10:
        return 1, "小雨/轻微水滴"
    return 0, "无雨"


def get_local_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


class Actuator:
    def __init__(self, name: str, pin: int, active_high: bool) -> None:
        self.name = name
        self.device = DigitalOutputDevice(pin=pin, active_high=active_high, initial_value=False)
        self.state = False

    def set_state(self, state: bool) -> None:
        if state:
            self.device.on()
        else:
            self.device.off()
        self.state = state

    def close(self) -> None:
        try:
            self.device.off()
        finally:
            self.device.close()


class SmartFarmApp:
    def __init__(self, config: SystemConfig) -> None:
        self.config = config
        self.running = True
        self.cleanup_done = False
        self.start_time = time.time()
        self.last_loop_time = time.time()
        self.last_network_ok_time = time.time()

        self.db_conn: Optional[sqlite3.Connection] = None
        self.db_lock = threading.Lock()
        # 关键修复：改成 RLock，避免嵌套加锁死锁
        self.state_lock = threading.RLock()

        self.http_server: Optional[ThreadingHTTPServer] = None
        self.http_thread: Optional[threading.Thread] = None
        self.watchdog_thread: Optional[threading.Thread] = None
        self.vision_worker: Optional[PlantVisionWorker] = None

        self.mqtt_client = None
        self.mqtt_connected = False

        self.dht_device = None
        self.gas_do = None
        self.gas_adc = None
        self.rain_do = None
        self.rain_adc = None
        self.soil_adc = None
        self.light_do = None
        self.light_adc = None

        self.actuators: dict[str, Actuator] = {}
        self.actuator_states = {name: False for name in ACTUATORS}
        self.actuator_modes = {name: "AUTO" for name in ACTUATORS}
        self.actuator_sources = {name: "INIT" for name in ACTUATORS}
        self.actuator_reasons = {name: "系统启动" for name in ACTUATORS}
        self.auto_intent_states = {name: False for name in ACTUATORS}
        self.control_overrides = {name: "" for name in ACTUATORS}

        # 三态：FORCE_ON / FORCE_OFF / AUTO
        self.manual_force_mode = {name: "AUTO" for name in ACTUATORS}

        self.telemetry_count = 0
        self.gas_alarm_active = False
        self.auto_fan_state = False
        self.auto_light_state = False
        self.auto_pump_state = False
        self.k210_gesture_state = {
            "enabled": config.k210_gesture_enabled,
            "connected": False,
            "source": "HTTP",
            "last_gesture": None,
            "last_action": "等待K210手势输入",
            "last_seen": None,
            "error": "",
        }
        self.last_dht_read_time = 0.0
        self.last_dht_temp: Optional[float] = None
        self.last_dht_humi: Optional[float] = None
        self.soil_air_value = config.soil_air_value
        self.soil_water_value = config.soil_water_value
        self.latest_payload = self.build_empty_payload()

    def build_vision_config(self) -> PlantVisionConfig:
        return PlantVisionConfig(
            enabled=self.config.vision_enabled,
            model_path=self.config.vision_model_path,
            fallback_model_path=self.config.vision_fallback_model_path,
            interval_seconds=self.config.vision_interval_seconds,
            inference_size=self.config.vision_inference_size,
            confidence_threshold=self.config.vision_confidence_threshold,
            stream_fps=self.config.vision_stream_fps,
            stream_jpeg_quality=self.config.vision_stream_jpeg_quality,
        )

    def build_threshold_payload(self) -> dict[str, Any]:
        return {
            "temp_high_on": self.config.temp_high_on,
            "temp_high_off": self.config.temp_high_off,
            "humid_high_on": self.config.humid_high_on,
            "humid_high_off": self.config.humid_high_off,
            "gas_alarm_on": self.config.gas_alarm_on,
            "gas_alarm_off": self.config.gas_alarm_off,
            "soil_dry_on": self.config.soil_dry_on,
            "soil_wet_off": self.config.soil_wet_off,
            "light_dark_on": self.config.light_dark_on,
            "light_bright_off": self.config.light_bright_off,
            "soil_air_value": self.soil_air_value,
            "soil_water_value": self.soil_water_value,
        }

    def build_empty_payload(self) -> dict[str, Any]:
        return {
            "timestamp": now_iso(),
            "uptime_seconds": 0,
            "mqtt_connected": False,
            "network_online": False,
            "offline_duration_seconds": 0,
            "history_count": 0,
            "sqlite_cache_count": 0,
            "control_cycle_ms": 0.0,
            "device_ip": get_local_ip(),
            "http_url_local": f"http://127.0.0.1:{self.config.http_port}",
            "http_url_lan": f"http://{get_local_ip()}:{self.config.http_port}",
            "temp": None,
            "humi": None,
            "gas_status": GAS_SAFE,
            "gas_adc": 0,
            "rain_status": RAIN_DRY,
            "rain_percent": 0.0,
            "rain_level": 0,
            "rain_level_text": "无雨",
            "soil_raw": 0,
            "soil_percent": 0.0,
            "light_value": 0,
            "light_digital": 0,
            "gas_alarm_active": False,
            "actuators": {name: False for name in ACTUATORS},
            "manual_modes": {name: "AUTO" for name in ACTUATORS},
            "actuator_sources": {name: "INIT" for name in ACTUATORS},
            "actuator_reasons": {name: "系统启动" for name in ACTUATORS},
            "auto_intents": {name: False for name in ACTUATORS},
            "control_overrides": {name: "" for name in ACTUATORS},
            "rules": [],
            "vision": {
                "enabled": self.config.vision_enabled,
                "status": "waiting",
                "message": "视觉识别模块等待启动",
                "risk_score": 0,
                "risk_level": "unknown",
                "health_status": "waiting",
                "dominant_problem": "等待识别",
                "detections": [],
                "suggestions": [],
                "annotated_image_url": "/api/vision/latest-image",
            },
            "k210_gesture": dict(self.k210_gesture_state) if hasattr(self, "k210_gesture_state") else {
                "enabled": self.config.k210_gesture_enabled,
                "connected": False,
                "source": "HTTP",
                "last_gesture": None,
                "last_action": "等待K210手势输入",
                "last_seen": None,
                "error": "",
            },
            "thresholds": self.build_threshold_payload(),
            "system": {
                "loop_interval_seconds": self.config.loop_interval_seconds,
                "http_port": self.config.http_port,
            },
        }

    def check_network_online(self) -> bool:
        try:
            socket.create_connection(("223.5.5.5", 53), timeout=1.5).close()
            self.last_network_ok_time = time.time()
            return True
        except Exception:
            return False

    def get_offline_duration_seconds(self, network_online: bool) -> int:
        if network_online:
            return 0
        return max(0, int(time.time() - self.last_network_ok_time))

    def load_calibration(self) -> None:
        if not CALIB_FILE.exists():
            LOGGER.info("未找到校准文件，使用当前默认/实测值")
            return
        try:
            data = json.loads(CALIB_FILE.read_text(encoding="utf-8"))
            self.soil_air_value = int(data.get("soil_air", self.soil_air_value))
            self.soil_water_value = int(data.get("soil_water", self.soil_water_value))
            LOGGER.info("已加载土壤校准值: 空气=%s, 水中=%s", self.soil_air_value, self.soil_water_value)
        except Exception as exc:
            LOGGER.error("加载校准文件失败: %s", exc)

    def init_database(self) -> bool:
        try:
            self.db_conn = sqlite3.connect(DB_PATH, check_same_thread=False)
            self.db_conn.row_factory = sqlite3.Row
            with self.db_lock:
                cursor = self.db_conn.cursor()

                # telemetry 保存每个控制周期的环境、执行器和控制耗时，用于断网缓存与历史曲线。
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS telemetry (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        temp REAL, humi REAL,
                        gas_status INTEGER, gas_adc INTEGER,
                        rain_status INTEGER, rain_percent REAL,
                        soil_raw INTEGER, soil_percent REAL,
                        light_raw INTEGER, light_digital INTEGER,
                        gas_alarm_active INTEGER,
                        fan_state INTEGER, light_state INTEGER, pump_state INTEGER, buzzer_state INTEGER,
                        fan_mode TEXT, light_mode TEXT, pump_mode TEXT, buzzer_mode TEXT,
                        control_cycle_ms REAL
                    )
                    """
                )

                # actuator_log 保存人工控制、自动控制和联动控制的动作记录，便于追溯。
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS actuator_log (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        actuator TEXT NOT NULL,
                        action TEXT NOT NULL,
                        mode TEXT NOT NULL,
                        source TEXT NOT NULL,
                        reason TEXT NOT NULL
                    )
                    """
                )

                cursor.execute("PRAGMA table_info(actuator_log)")
                columns = {row["name"] for row in cursor.fetchall()}
                if "mode" not in columns:
                    cursor.execute("ALTER TABLE actuator_log ADD COLUMN mode TEXT NOT NULL DEFAULT 'AUTO'")
                if "source" not in columns:
                    cursor.execute("ALTER TABLE actuator_log ADD COLUMN source TEXT NOT NULL DEFAULT 'MIGRATED'")

                cursor.execute("SELECT COUNT(*) AS c FROM telemetry")
                row = cursor.fetchone()
                self.telemetry_count = int(row["c"]) if row else 0

                self.db_conn.commit()

            LOGGER.info("数据库初始化成功: %s", DB_PATH)
            return True
        except Exception as exc:
            LOGGER.error("数据库初始化失败: %s", exc)
            return False

    def init_hardware(self) -> bool:
        try:
            LOGGER.info("初始化 DHT11...")
            self.dht_device = adafruit_dht.DHT11(self.config.dht_pin, use_pulseio=False)

            # 执行器统一封装为 Actuator，后续自动控制和手动控制共用同一套输出入口。
            self.actuators["fan"] = Actuator("fan", self.config.fan_pin, self.config.fan_active_high)
            self.actuators["light_strip"] = Actuator("light_strip", self.config.light_strip_pin, self.config.light_active_high)
            self.actuators["water_pump"] = Actuator("water_pump", self.config.water_pump_pin, self.config.pump_active_high)
            self.actuators["buzzer"] = Actuator("buzzer", self.config.buzzer_pin, self.config.buzzer_active_high)

            self.gas_do = Button(self.config.gas_do_pin, pull_up=True)
            self.gas_adc = MCP3008(channel=self.config.gas_adc_channel)

            # 雨滴 DO 为低电平触发，AO 用于显示湿润程度；GPIO12 对应当前实物接线。
            self.rain_do = Button(self.config.rain_do_pin, pull_up=True)
            self.rain_adc = MCP3008(channel=self.config.rain_adc_channel)

            self.soil_adc = MCP3008(channel=self.config.soil_adc_channel)

            self.light_do = Button(self.config.light_do_pin, pull_up=True)
            self.light_adc = MCP3008(channel=self.config.light_adc_channel)

            for actuator in self.actuators.values():
                actuator.set_state(False)

            LOGGER.info("硬件初始化成功")
            return True
        except Exception as exc:
            LOGGER.error("硬件初始化失败: %s", exc)
            LOGGER.error(traceback.format_exc())
            return False

    def init_mqtt(self) -> bool:
        try:
            try:
                self.mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
            except AttributeError:
                self.mqtt_client = mqtt.Client()

            self.mqtt_client.on_connect = self.on_mqtt_connect
            self.mqtt_client.on_disconnect = self.on_mqtt_disconnect
            self.mqtt_client.on_message = self.on_mqtt_message
            self.mqtt_client.connect(self.config.mqtt_broker, self.config.mqtt_port, self.config.mqtt_keepalive)
            self.mqtt_client.loop_start()
            LOGGER.info("MQTT 初始化完成: %s:%s", self.config.mqtt_broker, self.config.mqtt_port)
            return True
        except Exception as exc:
            self.mqtt_connected = False
            LOGGER.warning("MQTT 初始化失败，系统继续本地运行: %s", exc)
            return False

    def on_mqtt_connect(self, client, userdata, flags, rc) -> None:
        self.mqtt_connected = rc == 0
        if rc == 0:
            LOGGER.info("MQTT 连接成功")
            client.subscribe("control/command")
        else:
            LOGGER.error("MQTT 连接失败，返回码: %s", rc)

    def on_mqtt_disconnect(self, client, userdata, rc) -> None:
        self.mqtt_connected = False
        if self.running:
            LOGGER.warning("MQTT 已断开，系统继续本地自治运行")

    def on_mqtt_message(self, client, userdata, msg) -> None:
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            actuator = payload.get("actuator")
            requested = payload.get("mode") or payload.get("action")
            self.apply_manual_command(actuator, requested, source="MQTT")
        except Exception as exc:
            LOGGER.error("处理 MQTT 指令失败: %s", exc)

    def build_http_handler(self):
        app = self

        class DashboardHandler(BaseHTTPRequestHandler):
            server_version = "SmartFarmHTTP/1.0"

            def log_message(self, format: str, *args) -> None:
                LOGGER.info("HTTP - " + format, *args)

            def _write_json(self, payload: Any, status: int = 200) -> None:
                body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(body)

            def _write_text(self, body: str, content_type: str, status: int = 200) -> None:
                data = body.encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)

            def _write_bytes(self, body: bytes, content_type: str, status: int = 200) -> None:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(body)

            def _stream_vision_mjpeg(self) -> None:
                # 大屏通过 MJPEG 持续读取最新标注帧，不需要浏览器端安装插件。
                boundary = "edgeagri-yolo-frame"
                self.send_response(200)
                self.send_header("Content-Type", f"multipart/x-mixed-replace; boundary={boundary}")
                self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
                self.send_header("Pragma", "no-cache")
                self.send_header("Connection", "close")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()

                frame_interval = 1.0 / max(0.2, float(app.config.vision_stream_fps))
                last_frame_id = None

                while app.running:
                    result = app.get_vision_result()
                    frame_id = result.get("frame_id")
                    jpeg = app.get_vision_jpeg_bytes()

                    if jpeg is None:
                        # 线程刚启动时内存帧可能为空，此时回退到最近一次落盘图片。
                        image_path = app.get_vision_image_path()
                        if image_path and image_path.exists():
                            try:
                                jpeg = image_path.read_bytes()
                            except Exception:
                                jpeg = None

                    if jpeg and frame_id != last_frame_id:
                        try:
                            self.wfile.write(f"--{boundary}\r\n".encode("ascii"))
                            self.wfile.write(b"Content-Type: image/jpeg\r\n")
                            self.wfile.write(f"Content-Length: {len(jpeg)}\r\n\r\n".encode("ascii"))
                            self.wfile.write(jpeg)
                            self.wfile.write(b"\r\n")
                            self.wfile.flush()
                            last_frame_id = frame_id
                        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                            return
                        except Exception as exc:
                            LOGGER.debug("YOLO MJPEG stream stopped: %s", exc)
                            return

                    time.sleep(frame_interval)

            def do_OPTIONS(self) -> None:
                self.send_response(200)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type")
                self.end_headers()

            def do_GET(self) -> None:
                parsed = urlparse(self.path)
                path = parsed.path

                if path in ("/", "/dashboard", "/dashboard.html"):
                    if not DASHBOARD_FILE.exists():
                        self._write_text("dashboard.html 未找到", "text/plain; charset=utf-8", 404)
                        return
                    self._write_text(DASHBOARD_FILE.read_text(encoding="utf-8"), "text/html; charset=utf-8")
                    return

                if path == "/api/status":
                    self._write_json(app.get_latest_payload())
                    return

                if path == "/api/vision":
                    self._write_json(app.get_vision_result())
                    return

                if path == "/api/k210/gesture":
                    self._write_json(app.get_k210_gesture_state())
                    return

                if path == "/api/vision/view":
                    body = """<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>EdgeAgri YOLO Stream</title>
  <style>
    body{margin:0;background:#07130d;color:#d9ffe8;font-family:Arial,sans-serif}
    .wrap{min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:16px}
    h1{font-size:22px;color:#6dff9f;text-shadow:0 0 18px #1aff7a;margin:0 0 14px}
    img{max-width:96vw;max-height:82vh;border:1px solid #42ff91;border-radius:14px;box-shadow:0 0 28px rgba(66,255,145,.35)}
    p{color:#94d7b0;font-size:13px}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>EdgeAgri YOLO Vision Stream</h1>
    <img src="/api/vision/stream" alt="YOLO stream">
    <p>Low-rate async YOLO stream, control loop remains independent.</p>
  </div>
</body>
</html>"""
                    self._write_text(body, "text/html; charset=utf-8")
                    return

                if path == "/api/vision/stream":
                    self._stream_vision_mjpeg()
                    return

                if path == "/api/vision/latest-image":
                    image_path = app.get_vision_image_path()
                    if image_path and image_path.exists():
                        self._write_bytes(image_path.read_bytes(), "image/jpeg")
                    else:
                        self._write_json({"ok": False, "message": "暂无识别图片"}, status=404)
                    return

                if path == "/api/history":
                    qs = parse_qs(parsed.query)
                    limit = app.config.history_limit_default
                    if "limit" in qs:
                        try:
                            limit = max(10, min(int(qs["limit"][0]), 500))
                        except ValueError:
                            pass
                    self._write_json({"items": app.get_history(limit)})
                    return

                if path == "/api/actuator-log":
                    qs = parse_qs(parsed.query)
                    limit = app.config.actuator_log_limit_default
                    if "limit" in qs:
                        try:
                            limit = max(5, min(int(qs["limit"][0]), 100))
                        except ValueError:
                            pass
                    self._write_json({"items": app.get_actuator_logs(limit)})
                    return

                if path == "/api/ping":
                    self._write_json({"ok": True, "timestamp": now_iso()})
                    return

                self._write_json({"error": "not found"}, status=404)

            def do_POST(self) -> None:
                path = urlparse(self.path).path
                if path not in ("/api/control", "/api/k210/gesture"):
                    self._write_json({"error": "not found"}, status=404)
                    return

                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    payload = json.loads(self.rfile.read(length).decode("utf-8"))
                except Exception:
                    self._write_json({"ok": False, "message": "请求体必须为JSON"}, status=400)
                    return

                if path == "/api/k210/gesture":
                    ok, message = app.apply_k210_gesture(payload.get("gesture"), source="K210_HTTP")
                    self._write_json(
                        {"ok": ok, "message": message, "k210_gesture": app.get_k210_gesture_state(), "latest": app.get_latest_payload()},
                        status=int(HTTPStatus.OK if ok else HTTPStatus.BAD_REQUEST),
                    )
                    return

                actuator = payload.get("actuator")
                mode = payload.get("mode") or payload.get("action")
                ok, message = app.apply_manual_command(actuator, mode, source="HTTP")

                self._write_json(
                    {"ok": ok, "message": message, "latest": app.get_latest_payload()},
                    status=int(HTTPStatus.OK if ok else HTTPStatus.BAD_REQUEST),
                )

        return DashboardHandler

    def start_http_server(self) -> bool:
        try:
            self.http_server = ThreadingHTTPServer((self.config.http_host, self.config.http_port), self.build_http_handler())
            self.http_thread = threading.Thread(target=self.http_server.serve_forever, daemon=True)
            self.http_thread.start()
            LOGGER.info("HTTP 控制台已启动: http://0.0.0.0:%s", self.config.http_port)
            return True
        except Exception as exc:
            LOGGER.error("HTTP 服务启动失败: %s", exc)
            return False

    def start_watchdog(self) -> None:
        self.watchdog_thread = threading.Thread(target=self.watchdog_worker, daemon=True)
        self.watchdog_thread.start()

    def start_vision_worker(self) -> None:
        # 视觉识别独立运行，主循环只读取最新结果，保证执行器控制实时性。
        self.vision_worker = PlantVisionWorker(
            config=self.build_vision_config(),
            project_root=PROJECT_ROOT,
            environment_provider=self.get_latest_payload,
        )
        self.vision_worker.start()

    def watchdog_worker(self) -> None:
        while self.running:
            time.sleep(1)
            if time.time() - self.last_loop_time > self.config.watchdog_timeout_seconds:
                LOGGER.error("看门狗超时，主循环可能阻塞，系统退出")
                self.cleanup(exit_program=False)
                os._exit(1)

    def read_dht_sensor(self) -> tuple[Optional[float], Optional[float]]:
        if self.dht_device is None:
            return None, None

        now = time.time()
        if now - self.last_dht_read_time < self.config.dht_cache_seconds:
            return self.last_dht_temp, self.last_dht_humi

        self.last_dht_read_time = now
        try:
            temp = self.dht_device.temperature
            humi = self.dht_device.humidity
            if temp is not None and humi is not None and 0 <= temp <= 50 and 5 <= humi <= 95:
                self.last_dht_temp = round(float(temp), 1)
                self.last_dht_humi = round(float(humi), 1)
        except RuntimeError:
            pass
        except Exception as exc:
            LOGGER.error("DHT11 异常: %s", exc)

        return self.last_dht_temp, self.last_dht_humi

    def read_gas_sensor(self) -> tuple[int, int]:
        if self.gas_do is None or self.gas_adc is None:
            return GAS_SAFE, 0
        return (GAS_DANGER if self.gas_do.is_pressed else GAS_SAFE), int(self.gas_adc.value * 1023)

    def read_rain_sensor(self) -> tuple[int, float]:
        if self.rain_do is None or self.rain_adc is None:
            return RAIN_DRY, 0.0
        status = RAIN_WET if self.rain_do.is_pressed else RAIN_DRY
        raw_percent = round((1 - self.rain_adc.value) * 100, 1)
        # DO 已触发时优先认定有雨；AO 只作为雨量展示和分级参考。
        if status == RAIN_WET:
            return status, max(raw_percent, 70.0)
        # 部分雨滴模块干燥时 AO 会反向偏高，DO 未触发时按干燥处理，避免误报警。
        if raw_percent >= 85:
            return status, 0.0
        return status, raw_percent

    def read_soil_sensor(self) -> tuple[int, float]:
        if self.soil_adc is None:
            return 0, 0.0
        raw = int(self.soil_adc.value * 1023)
        percent = clamp(map_value(raw, self.soil_water_value, self.soil_air_value, 100, 0), 0, 100)
        return raw, round(percent, 1)

    def read_light_sensor(self) -> tuple[int, int]:
        if self.light_do is None or self.light_adc is None:
            return 0, 0
        digital = 1 if self.light_do.is_pressed else 0
        return int(self.light_adc.value * 1023), digital

    def high_hysteresis(self, current: bool, value: float, on_threshold: float, off_threshold: float) -> bool:
        if current:
            return value > off_threshold
        return value >= on_threshold

    def low_hysteresis(self, current: bool, value: float, on_threshold: float, off_threshold: float) -> bool:
        if current:
            return value < off_threshold
        return value <= on_threshold

    def update_alarm_state(self, gas_status: int, gas_adc: int) -> None:
        if self.gas_alarm_active:
            if gas_status == GAS_SAFE and gas_adc <= self.config.gas_alarm_off:
                self.gas_alarm_active = False
        else:
            if gas_status == GAS_DANGER or gas_adc >= self.config.gas_alarm_on:
                self.gas_alarm_active = True

    def compute_auto_control(self, snapshot: dict[str, Any]) -> tuple[dict[str, bool], list[str]]:
        rules: list[str] = []
        temp = snapshot["temp"]
        humi = snapshot["humi"]
        soil_percent = snapshot["soil_percent"]
        light_raw = snapshot["light_value"]
        rain_level, rain_level_text = classify_rain_level(snapshot["rain_status"], snapshot["rain_percent"])

        # 温湿度、土壤湿度和光照均采用回差控制，减少阈值附近的频繁抖动。
        if temp is not None or humi is not None:
            temp_on = temp is not None and temp >= self.config.temp_high_on
            humi_on = humi is not None and humi >= self.config.humid_high_on
            temp_hold = temp is not None and temp > self.config.temp_high_off
            humi_hold = humi is not None and humi > self.config.humid_high_off
            if self.auto_fan_state:
                self.auto_fan_state = temp_hold or humi_hold
            else:
                self.auto_fan_state = temp_on or humi_on

        self.auto_pump_state = self.low_hysteresis(
            self.auto_pump_state, soil_percent, self.config.soil_dry_on, self.config.soil_wet_off
        )

        self.auto_light_state = self.high_hysteresis(
            self.auto_light_state, light_raw, self.config.light_dark_on, self.config.light_bright_off
        )

        rules.append(f"温湿度判定: {'风扇开启' if self.auto_fan_state else '风扇关闭'} | T={temp}℃ H={humi}%")
        rules.append(f"土壤判定: {'水泵开启' if self.auto_pump_state else '水泵关闭'} | 土壤湿度={soil_percent}%")
        rules.append(f"光照判定: {'补光开启' if self.auto_light_state else '补光关闭'} | 光照raw={light_raw}")
        rules.append(f"雨滴判定: {rain_level_text} | 雨滴={snapshot['rain_percent']}% 等级={rain_level}")
        rules.append(f"烟雾判定: {'报警联动中' if self.gas_alarm_active else '环境安全'} | 烟雾raw={snapshot['gas_adc']}")

        # 烟雾报警具有最高优先级，可同时拉起风扇与蜂鸣器。
        return {
            "fan": self.auto_fan_state or self.gas_alarm_active,
            "light_strip": self.auto_light_state,
            "water_pump": self.auto_pump_state,
            "buzzer": self.gas_alarm_active,
        }, rules

    def actuate(self, actuator: str, state: bool, source: str, reason: str) -> None:
        device = self.actuators.get(actuator)
        if device is None:
            return

        with self.state_lock:
            current_mode = self.manual_force_mode[actuator]
            self.actuator_modes[actuator] = current_mode
            self.actuator_sources[actuator] = source
            self.actuator_reasons[actuator] = reason

            if self.actuator_states[actuator] == state:
                self.refresh_live_payload_state()
                return

            device.set_state(state)
            self.actuator_states[actuator] = state
            self.refresh_live_payload_state()

        LOGGER.info(
            "[执行器] %s -> %s | mode=%s | source=%s | reason=%s",
            actuator,
            "ON" if state else "OFF",
            current_mode,
            source,
            reason,
        )
        self.insert_actuator_log(
            actuator,
            "ON" if state else "OFF",
            current_mode,
            source,
            reason,
        )

    def apply_resolved_control(self, auto_states: dict[str, bool]) -> None:
        self.auto_intent_states = dict(auto_states)
        self.control_overrides = {name: "" for name in ACTUATORS}

        for actuator in ACTUATORS:
            mode = self.manual_force_mode[actuator]

            # 手动强制模式用于比赛演示和远程应急，优先级高于自动规则。
            if mode == "FORCE_ON":
                if not auto_states[actuator]:
                    self.control_overrides[actuator] = "自动规则建议关闭，但手动强制常开"
                self.actuate(actuator, True, "MANUAL_FORCE_ON", "前端/远程手动强制常开")
                continue

            if mode == "FORCE_OFF":
                if auto_states[actuator]:
                    self.control_overrides[actuator] = "自动规则建议开启，但手动强制关闭"
                self.actuate(actuator, False, "MANUAL_FORCE_OFF", "前端/远程手动强制关闭")
                continue

            if actuator == "fan" and self.gas_alarm_active:
                self.actuate(actuator, True, "AUTO_SMOKE_ALARM", "烟雾报警联动风扇")
                continue

            if actuator == "buzzer" and self.gas_alarm_active:
                self.actuate(actuator, True, "AUTO_SMOKE_ALARM", "烟雾报警联动蜂鸣器")
                continue

            reason_map = {
                "fan": "温湿度自动控制",
                "light_strip": "光照自动补光",
                "water_pump": "土壤湿度自动灌溉",
                "buzzer": "烟雾安全，蜂鸣器关闭",
            }
            self.actuate(actuator, auto_states[actuator], "AUTO_RULE", reason_map[actuator])

    def apply_manual_command(self, actuator: Any, requested: Any, source: str) -> tuple[bool, str]:
        if actuator not in ACTUATORS:
            return False, f"未知执行器: {actuator}"

        mode_text = str(requested or "").upper()

        # 前端、MQTT 和手势控制统一映射为三态：强制开启、强制关闭、恢复自动。
        if mode_text in {"ON", "FORCE_ON", "MANUAL_ON"}:
            new_mode = "FORCE_ON"
        elif mode_text in {"OFF", "FORCE_OFF", "MANUAL_OFF"}:
            new_mode = "FORCE_OFF"
        elif mode_text in {"AUTO", "RELEASE", "CLEAR"}:
            new_mode = "AUTO"
        else:
            return False, f"未知控制模式: {requested}"

        with self.state_lock:
            self.manual_force_mode[actuator] = new_mode
            self.actuator_modes[actuator] = new_mode
            self.actuator_sources[actuator] = source
            self.actuator_reasons[actuator] = {
                "FORCE_ON": "手动强制常开",
                "FORCE_OFF": "手动强制关闭",
                "AUTO": "恢复自动判定",
            }[new_mode]
            snapshot = dict(self.latest_payload)

        LOGGER.info("[手动控制] actuator=%s | mode=%s | source=%s", actuator, new_mode, source)

        if new_mode == "FORCE_ON":
            self.actuate(actuator, True, "MANUAL_FORCE_ON", "前端/远程手动强制常开")
        elif new_mode == "FORCE_OFF":
            self.actuate(actuator, False, "MANUAL_FORCE_OFF", "前端/远程手动强制关闭")
        else:
            auto_states, _ = self.compute_auto_control(snapshot)
            self.apply_resolved_control(auto_states)

        self.publish_mqtt(self.get_latest_payload())
        return True, "控制命令已执行"

    def speak_environment(self) -> str:
        payload = self.get_latest_payload()
        temp = payload.get("temp")
        humi = payload.get("humi")
        text = f"当前温度{temp if temp is not None else '未知'}度，湿度{humi if humi is not None else '未知'}%"
        try:
            subprocess.Popen(["espeak-ng", "-v", "zh", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            try:
                subprocess.Popen(["espeak", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                LOGGER.info("[K210手势播报] %s", text)
        return text

    def apply_k210_gesture(self, gesture: Any, source: str = "K210_HTTP") -> tuple[bool, str]:
        match = re.search(r"\d+", str(gesture or ""))
        if not match:
            return False, f"无效手势: {gesture}"

        gesture_id = int(match.group(0))
        action_map = {
            1: ("fan", "FORCE_ON", "手势1：风扇强制开启"),
            2: ("fan", "AUTO", "手势2：风扇恢复自动逻辑"),
            3: ("water_pump", "FORCE_ON", "手势3：水泵强制开启"),
            4: ("water_pump", "AUTO", "手势4：水泵恢复自动逻辑"),
            5: ("light_strip", "FORCE_ON", "手势5：补光灯强制开启"),
            6: ("light_strip", "AUTO", "手势6：补光灯恢复自动逻辑"),
        }

        if gesture_id == 7:
            message = self.speak_environment()
            ok = True
            action_text = f"手势7：播报温湿度 | {message}"
        elif gesture_id in action_map:
            actuator, mode, action_text = action_map[gesture_id]
            ok, message = self.apply_manual_command(actuator, mode, source=source)
            if not ok:
                return ok, message
        else:
            return False, f"未定义手势: {gesture_id}"

        with self.state_lock:
            self.k210_gesture_state.update(
                {
                    "enabled": self.config.k210_gesture_enabled,
                    "connected": True,
                    "source": source,
                    "last_gesture": gesture_id,
                    "last_action": action_text,
                    "last_seen": now_iso(),
                    "error": "",
                }
            )
            self.latest_payload["k210_gesture"] = dict(self.k210_gesture_state)

        LOGGER.info("[K210手势] gesture=%s | %s", gesture_id, action_text)
        self.publish_mqtt(self.get_latest_payload())
        return True, action_text

    def insert_actuator_log(self, actuator: str, action: str, mode: str, source: str, reason: str) -> None:
        if self.db_conn is None:
            return
        try:
            with self.db_lock:
                cursor = self.db_conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO actuator_log (timestamp, actuator, action, mode, source, reason)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (now_iso(), actuator, action, mode, source, reason),
                )
                self.db_conn.commit()
        except Exception as exc:
            LOGGER.error("写入执行器日志失败: %s", exc)

    def insert_telemetry(self, payload: dict[str, Any]) -> None:
        if self.db_conn is None:
            return
        try:
            with self.db_lock:
                cursor = self.db_conn.cursor()
                # 每轮数据先写入本地 SQLite，再发布到网络侧，断网时仍保留完整记录。
                cursor.execute(
                    """
                    INSERT INTO telemetry (
                        timestamp, temp, humi, gas_status, gas_adc, rain_status, rain_percent,
                        soil_raw, soil_percent, light_raw, light_digital, gas_alarm_active,
                        fan_state, light_state, pump_state, buzzer_state,
                        fan_mode, light_mode, pump_mode, buzzer_mode, control_cycle_ms
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        payload["timestamp"],
                        payload["temp"],
                        payload["humi"],
                        payload["gas_status"],
                        payload["gas_adc"],
                        payload["rain_status"],
                        payload["rain_percent"],
                        payload["soil_raw"],
                        payload["soil_percent"],
                        payload["light_value"],
                        payload["light_digital"],
                        int(payload["gas_alarm_active"]),
                        int(payload["actuators"]["fan"]),
                        int(payload["actuators"]["light_strip"]),
                        int(payload["actuators"]["water_pump"]),
                        int(payload["actuators"]["buzzer"]),
                        payload["manual_modes"]["fan"],
                        payload["manual_modes"]["light_strip"],
                        payload["manual_modes"]["water_pump"],
                        payload["manual_modes"]["buzzer"],
                        payload["control_cycle_ms"],
                    ),
                )
                self.db_conn.commit()
                self.telemetry_count += 1
        except Exception as exc:
            LOGGER.error("写入遥测数据失败: %s", exc)

    def get_history(self, limit: int) -> list[dict[str, Any]]:
        if self.db_conn is None:
            return []

        try:
            with self.db_lock:
                cursor = self.db_conn.cursor()
                cursor.execute(
                    """
                    SELECT timestamp, temp, humi, gas_status, gas_adc, rain_status, rain_percent,
                           soil_raw, soil_percent, light_raw, light_digital, gas_alarm_active,
                           fan_state, light_state, pump_state, buzzer_state,
                           fan_mode, light_mode, pump_mode, buzzer_mode, control_cycle_ms
                    FROM telemetry
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (limit,),
                )
                rows = cursor.fetchall()

            items = []
            for row in reversed(rows):
                items.append(
                    {
                        "timestamp": row["timestamp"],
                        "temp": row["temp"],
                        "humi": row["humi"],
                        "gas_status": row["gas_status"],
                        "gas_adc": row["gas_adc"],
                        "rain_status": row["rain_status"],
                        "rain_percent": row["rain_percent"],
                        "soil_raw": row["soil_raw"],
                        "soil_percent": row["soil_percent"],
                        "light_value": row["light_raw"],
                        "light_digital": row["light_digital"],
                        "gas_alarm_active": bool(row["gas_alarm_active"]),
                        "actuators": {
                            "fan": bool(row["fan_state"]),
                            "light_strip": bool(row["light_state"]),
                            "water_pump": bool(row["pump_state"]),
                            "buzzer": bool(row["buzzer_state"]),
                        },
                        "manual_modes": {
                            "fan": row["fan_mode"],
                            "light_strip": row["light_mode"],
                            "water_pump": row["pump_mode"],
                            "buzzer": row["buzzer_mode"],
                        },
                        "control_cycle_ms": row["control_cycle_ms"],
                    }
                )
            return items
        except Exception as exc:
            LOGGER.error("读取历史数据失败: %s", exc)
            return []

    def get_actuator_logs(self, limit: int) -> list[dict[str, Any]]:
        if self.db_conn is None:
            return []

        try:
            with self.db_lock:
                cursor = self.db_conn.cursor()
                cursor.execute(
                    """
                    SELECT timestamp, actuator, action, mode, source, reason
                    FROM actuator_log
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (limit,),
                )
                rows = cursor.fetchall()
            return [dict(row) for row in rows]
        except Exception as exc:
            LOGGER.error("读取执行器日志失败: %s", exc)
            return []

    def get_latest_payload(self) -> dict[str, Any]:
        with self.state_lock:
            return json.loads(json.dumps(self.latest_payload, ensure_ascii=False))

    def get_k210_gesture_state(self) -> dict[str, Any]:
        with self.state_lock:
            return dict(self.k210_gesture_state)

    def get_vision_result(self) -> dict[str, Any]:
        if self.vision_worker is None:
            return self.latest_payload.get("vision", {})
        return self.vision_worker.get_latest()

    def get_vision_image_path(self) -> Optional[Path]:
        if self.vision_worker is None:
            return None
        return self.vision_worker.latest_image_path

    def get_vision_jpeg_bytes(self) -> Optional[bytes]:
        if self.vision_worker is None:
            return None
        return self.vision_worker.get_latest_jpeg_bytes()

    def update_latest_payload(self, payload: dict[str, Any]) -> None:
        with self.state_lock:
            self.latest_payload = payload

    def refresh_live_payload_state(self) -> None:
        network_online = self.check_network_online()
        rain_level, rain_level_text = classify_rain_level(
            self.latest_payload.get("rain_status", RAIN_DRY),
            self.latest_payload.get("rain_percent", 0.0),
        )
        with self.state_lock:
            self.latest_payload["timestamp"] = now_iso()
            self.latest_payload["uptime_seconds"] = int(time.time() - self.start_time)
            self.latest_payload["mqtt_connected"] = self.mqtt_connected
            self.latest_payload["network_online"] = network_online
            self.latest_payload["offline_duration_seconds"] = self.get_offline_duration_seconds(network_online)
            self.latest_payload["history_count"] = self.telemetry_count
            self.latest_payload["sqlite_cache_count"] = self.telemetry_count
            self.latest_payload["gas_alarm_active"] = self.gas_alarm_active
            self.latest_payload["rain_level"] = rain_level
            self.latest_payload["rain_level_text"] = rain_level_text
            self.latest_payload["actuators"] = dict(self.actuator_states)
            self.latest_payload["manual_modes"] = dict(self.actuator_modes)
            self.latest_payload["actuator_sources"] = dict(self.actuator_sources)
            self.latest_payload["actuator_reasons"] = dict(self.actuator_reasons)
            self.latest_payload["auto_intents"] = dict(self.auto_intent_states)
            self.latest_payload["control_overrides"] = dict(self.control_overrides)
            self.latest_payload["vision"] = self.get_vision_result()
            self.latest_payload["k210_gesture"] = dict(self.k210_gesture_state)
            self.latest_payload["thresholds"] = self.build_threshold_payload()
            self.latest_payload["device_ip"] = get_local_ip()
            self.latest_payload["http_url_local"] = f"http://127.0.0.1:{self.config.http_port}"
            self.latest_payload["http_url_lan"] = f"http://{get_local_ip()}:{self.config.http_port}"

    def publish_mqtt(self, payload: dict[str, Any]) -> None:
        if self.mqtt_client is None or not self.mqtt_connected:
            return
        try:
            self.mqtt_client.publish("sensor/data", json.dumps(payload, ensure_ascii=False))
        except Exception as exc:
            LOGGER.error("MQTT 发布失败: %s", exc)

    def build_payload(
        self,
        temp: Optional[float],
        humi: Optional[float],
        gas_status: int,
        gas_adc: int,
        rain_status: int,
        rain_percent: float,
        soil_raw: int,
        soil_percent: float,
        light_value: int,
        light_digital: int,
        rules: list[str],
        control_cycle_ms: float,
    ) -> dict[str, Any]:
        network_online = self.check_network_online()
        rain_level, rain_level_text = classify_rain_level(rain_status, rain_percent)
        return {
            "timestamp": now_iso(),
            "uptime_seconds": int(time.time() - self.start_time),
            "mqtt_connected": self.mqtt_connected,
            "network_online": network_online,
            "offline_duration_seconds": self.get_offline_duration_seconds(network_online),
            "history_count": self.telemetry_count,
            "sqlite_cache_count": self.telemetry_count,
            "control_cycle_ms": round(control_cycle_ms, 1),
            "device_ip": get_local_ip(),
            "http_url_local": f"http://127.0.0.1:{self.config.http_port}",
            "http_url_lan": f"http://{get_local_ip()}:{self.config.http_port}",
            "temp": temp,
            "humi": humi,
            "gas_status": gas_status,
            "gas_adc": gas_adc,
            "rain_status": rain_status,
            "rain_percent": rain_percent,
            "rain_level": rain_level,
            "rain_level_text": rain_level_text,
            "soil_raw": soil_raw,
            "soil_percent": soil_percent,
            "light_value": light_value,
            "light_digital": light_digital,
            "gas_alarm_active": self.gas_alarm_active,
            "actuators": dict(self.actuator_states),
            "manual_modes": dict(self.actuator_modes),
            "actuator_sources": dict(self.actuator_sources),
            "actuator_reasons": dict(self.actuator_reasons),
            "auto_intents": dict(self.auto_intent_states),
            "control_overrides": dict(self.control_overrides),
            "rules": rules,
            "vision": self.get_vision_result(),
            "k210_gesture": dict(self.k210_gesture_state),
            "thresholds": self.build_threshold_payload(),
            "system": {
                "loop_interval_seconds": self.config.loop_interval_seconds,
                "http_port": self.config.http_port,
            },
        }

    def print_loop_log(self, payload: dict[str, Any]) -> None:
        LOGGER.info(
            "[RAW] temp=%s humi=%s gas=(%s,%s) rain=(%s,%s) soil=(%s,%s%%) light=(%s,%s)",
            payload["temp"],
            payload["humi"],
            payload["gas_status"],
            payload["gas_adc"],
            payload["rain_status"],
            payload["rain_percent"],
            payload["soil_raw"],
            payload["soil_percent"],
            payload["light_value"],
            payload["light_digital"],
        )
        LOGGER.info(
            "[状态] 风扇=%s(%s) | 光带=%s(%s) | 水泵=%s(%s) | 蜂鸣器=%s(%s)",
            "开" if payload["actuators"]["fan"] else "关",
            payload["manual_modes"]["fan"],
            "开" if payload["actuators"]["light_strip"] else "关",
            payload["manual_modes"]["light_strip"],
            "开" if payload["actuators"]["water_pump"] else "关",
            payload["manual_modes"]["water_pump"],
            "开" if payload["actuators"]["buzzer"] else "关",
            payload["manual_modes"]["buzzer"],
        )
        overrides = [f"{name}: {reason}" for name, reason in payload.get("control_overrides", {}).items() if reason]
        if overrides:
            LOGGER.warning("[手动覆盖] %s", " | ".join(overrides))

    def run(self) -> None:
        LOGGER.info("=" * 78)
        LOGGER.info("树莓派智慧农业边缘计算控制系统启动")
        LOGGER.info("本地闭环: 温湿度->风扇 | 土壤->水泵 | 光照->补光 | 烟雾->风扇+蜂鸣器")
        LOGGER.info("前端控制语义: ON=强制开启 | OFF=强制关闭 | AUTO=恢复自动判定")
        LOGGER.info("=" * 78)

        self.load_calibration()

        if not self.init_hardware():
            raise SystemExit(1)

        if not self.init_database():
            raise SystemExit(1)

        self.init_mqtt()
        self.start_http_server()
        self.start_vision_worker()
        self.start_watchdog()

        LOGGER.info("系统运行中，本机打开: http://127.0.0.1:%s", self.config.http_port)
        LOGGER.info("局域网打开: http://%s:%s", get_local_ip(), self.config.http_port)

        while self.running:
            loop_start = time.time()
            self.last_loop_time = loop_start

            # 主循环顺序：采集传感器 -> 计算规则 -> 执行动作 -> 存储与发布状态。
            temp, humi = self.read_dht_sensor()
            gas_status, gas_adc = self.read_gas_sensor()
            rain_status, rain_percent = self.read_rain_sensor()
            soil_raw, soil_percent = self.read_soil_sensor()
            light_value, light_digital = self.read_light_sensor()

            sensor_snapshot = {
                "temp": temp,
                "humi": humi,
                "gas_status": gas_status,
                "gas_adc": gas_adc,
                "rain_status": rain_status,
                "rain_percent": rain_percent,
                "soil_raw": soil_raw,
                "soil_percent": soil_percent,
                "light_value": light_value,
                "light_digital": light_digital,
            }

            self.update_alarm_state(gas_status, gas_adc)
            auto_states, rules = self.compute_auto_control(sensor_snapshot)
            self.apply_resolved_control(auto_states)

            payload = self.build_payload(
                temp,
                humi,
                gas_status,
                gas_adc,
                rain_status,
                rain_percent,
                soil_raw,
                soil_percent,
                light_value,
                light_digital,
                rules,
                (time.time() - loop_start) * 1000.0,
            )

            self.insert_telemetry(payload)
            payload["history_count"] = self.telemetry_count
            payload["sqlite_cache_count"] = self.telemetry_count

            self.update_latest_payload(payload)
            self.publish_mqtt(payload)
            self.print_loop_log(payload)

            self.last_loop_time = time.time()

            sleep_time = max(0.0, self.config.loop_interval_seconds - (time.time() - loop_start))
            if sleep_time > 0:
                time.sleep(sleep_time)

    def cleanup(self, signum=None, frame=None, exit_program: bool = True) -> None:
        if self.cleanup_done:
            if exit_program:
                raise SystemExit(0)
            return

        self.cleanup_done = True
        self.running = False
        LOGGER.info("开始释放资源...")

        try:
            if self.http_server is not None:
                try:
                    self.http_server.shutdown()
                except Exception:
                    pass
                try:
                    self.http_server.server_close()
                except Exception:
                    pass

            if self.mqtt_client is not None:
                try:
                    self.mqtt_client.loop_stop()
                except Exception:
                    pass
                try:
                    self.mqtt_client.disconnect()
                except Exception:
                    pass

            if self.vision_worker is not None:
                try:
                    self.vision_worker.stop()
                except Exception:
                    pass

            for sensor in (self.gas_do, self.rain_do, self.light_do):
                if sensor is not None:
                    try:
                        sensor.close()
                    except Exception:
                        pass

            for sensor in (self.gas_adc, self.rain_adc, self.soil_adc, self.light_adc):
                if sensor is not None:
                    try:
                        sensor.close()
                    except Exception:
                        pass

            if self.dht_device is not None:
                try:
                    self.dht_device.exit()
                except Exception:
                    try:
                        self.dht_device.deinit()
                    except Exception:
                        pass

            for actuator in self.actuators.values():
                try:
                    actuator.close()
                except Exception:
                    pass

            if self.db_conn is not None:
                try:
                    self.db_conn.close()
                except Exception:
                    pass
        finally:
            LOGGER.info("资源释放完成")

        if exit_program:
            raise SystemExit(0)


APP = SmartFarmApp(CONFIG)


def handle_signal(signum, frame) -> None:
    APP.cleanup(signum=signum, frame=frame, exit_program=True)


def main() -> None:
    signal(SIGINT, handle_signal)
    try:
        signal(SIGTERM, handle_signal)
    except Exception:
        pass

    try:
        APP.run()
    except KeyboardInterrupt:
        LOGGER.info("用户中断系统运行")
    except SystemExit:
        raise
    except Exception as exc:
        LOGGER.error("主程序异常: %s", exc)
        LOGGER.error(traceback.format_exc())
    finally:
        APP.cleanup(exit_program=False)


if __name__ == "__main__":
    main()
