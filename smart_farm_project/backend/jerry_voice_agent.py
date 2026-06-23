#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Jerry Voice Agent for EdgeAgri.

This process is intentionally independent from smart_farm.py and YOLO.
It reads local HTTP APIs, performs fast local intent handling, and speaks
through the configured audio output. No cloud LLM is required.
"""

from __future__ import annotations

import argparse
import warnings

warnings.filterwarnings("ignore", category=DeprecationWarning)

import audioop
import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any


BASE_URL = os.environ.get("EDGEAGRI_BASE_URL", "http://127.0.0.1:8080")
MODEL_DIR = Path(os.environ.get("JERRY_VOSK_MODEL", "/home/pi/smart_farm_project/backend/models/vosk-model-small-cn-0.22"))
TTS_CACHE_DIR = Path(os.environ.get("JERRY_TTS_CACHE", "/tmp/edgeagri_jerry_tts_cache"))
DEEPSEEK_BASE_URL = os.environ.get("JERRY_DEEPSEEK_BASE_URL", os.environ.get("ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic")).rstrip("/")
DEEPSEEK_API_KEY = os.environ.get("JERRY_DEEPSEEK_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN", "")
DEEPSEEK_MODEL = os.environ.get("JERRY_DEEPSEEK_MODEL", os.environ.get("ANTHROPIC_MODEL", "deepseek-v4-pro[1m]"))

ACTUATOR_NAMES = {
    "fan": "散热风扇",
    "light_strip": "补光灯",
    "water_pump": "灌溉水泵",
    "buzzer": "蜂鸣器",
}

WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]

LOCAL_KNOWLEDGE: list[tuple[tuple[str, ...], str]] = [
    (
        ("边缘计算", "低延时", "云边协同"),
        "边缘计算就是把关键判断放在现场设备上做。你的项目里，树莓派就是田间大脑，断网时也能本地控制水泵、风扇和补光灯，所以延时更低、可靠性更强。",
    ),
    (
        ("yolo", "视觉识别", "病虫害识别", "摄像头识别"),
        "YOLO 适合做植物病虫害巡检。更成熟的做法不是一直满帧检测，而是普通画面实时显示，隔几秒做一次智能识别，发现异常再保存图片、类别和置信度。",
    ),
    (
        ("mqtt", "消息队列", "通信协议"),
        "MQTT 是一种轻量级发布订阅协议，很适合物联网。你的树莓派、APP、电脑总控平台都可以通过主题通信，既低延时，也方便扩展。",
    ),
    (
        ("树莓派", "raspberry"),
        "树莓派在这个项目里承担边缘节点角色：采集传感器、运行控制规则、驱动继电器、管理摄像头和语音助手。它不是普通主机，而是现场自治控制核心。",
    ),
    (
        ("专利", "创新点", "比赛亮点"),
        "你的亮点可以概括为：云边协同、断网自治、多传感融合、YOLO视觉诊断、语音智能体和低成本家庭园艺终端。不要只说监控，要强调它能本地决策和主动建议。",
    ),
    (
        ("浇水", "灌溉", "水分管理"),
        "家庭园艺浇水要避免只看表层土。更稳妥的是结合土壤湿度、天气和植物状态判断。一般叶片萎蔫且土壤偏干，才优先浇水；如果土壤湿但叶片蔫，要先考虑根系或通风问题。",
    ),
    (
        ("补光", "光照", "灯带"),
        "补光建议优先保证稳定时长，而不是一味增强亮度。幼苗和叶菜通常更依赖均匀光照，光照不足时可以开启补光，但也要避免长时间高强度照射导致叶片 stress。",
    ),
    (
        ("叶子发黄", "黄叶", "叶片发黄"),
        "叶片发黄可能来自缺水、积水烂根、缺肥、光照不足或病害。你的系统可以用土壤湿度和光照先排除环境因素，再用 YOLO 看叶片是否有斑点或虫咬。",
    ),
    (
        ("烟雾", "安全", "报警"),
        "烟雾传感器在作品里属于安全监测模块。检测异常时蜂鸣器和风扇联动，这能体现系统不仅管植物，也保护家庭种植环境。",
    ),
]

JOKES = [
    "为什么水泵不爱迟到？因为它一听到土壤喊渴，就立刻开工。",
    "我刚才问补光灯累不累，它说还好，毕竟它每天都很亮眼。",
    "如果植物会发朋友圈，它今天大概会写：已被杰瑞安排得明明白白。",
]

CN_NUMBERS = {
    "零": 0,
    "一": 1,
    "二": 2,
    "两": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
    "十": 10,
}

ASR_GRAMMAR = [
    "杰瑞",
    "你好 杰瑞",
    "你好 杰瑞 你 是 谁",
    "你好 杰瑞 你 能 做 什么",
    "杰瑞 现在 环境 状态 情况 怎么样",
    "杰瑞 现在 环境 状态 怎么样",
    "现在 环境 状态 情况 怎么样",
    "环境 状态 情况 怎么样",
    "杰瑞 温度",
    "杰瑞 湿度",
    "杰瑞 状态",
    "杰瑞 环境 状态",
    "杰瑞 开 水泵",
    "杰瑞 关 水泵",
    "杰瑞 打开 水泵",
    "杰瑞 关闭 水泵",
    "杰瑞 水泵 开",
    "杰瑞 水泵 关",
    "杰瑞 水泵 打开",
    "杰瑞 水泵 关闭",
    "杰瑞 开 灯",
    "杰瑞 关 灯",
    "杰瑞 开 补光 灯",
    "杰瑞 关 补光 灯",
    "杰瑞 开 补光 带",
    "杰瑞 关 补光 带",
    "杰瑞 打开 补光 灯带",
    "杰瑞 关闭 补光 灯带",
    "杰瑞 补光 灯带 开",
    "杰瑞 补光 灯带 关",
    "杰瑞 补光 灯 开",
    "杰瑞 补光 灯 关",
    "杰瑞 补光 带 开",
    "杰瑞 补光 带 关",
    "杰瑞 灯 开",
    "杰瑞 灯 关",
    "杰瑞 开 风扇",
    "杰瑞 关 风扇",
    "杰瑞 风扇 开",
    "杰瑞 风扇 关",
    "杰瑞 风扇 打开",
    "杰瑞 风扇 关闭",
    "杰瑞 介绍 视觉 识别",
    "杰瑞 介绍 病虫害 识别",
    "杰瑞 介绍 比赛 亮点",
    "杰瑞 你 接入 了 什么 模型",
    "杰瑞 接入 什么 模型",
    "温度",
    "湿度",
    "状态",
    "环境 状态",
    "现在 温度 多少",
    "现在 空气 湿度 多少",
    "现在 环境 状态 怎么样",
    "开 水泵",
    "关 水泵",
    "打开 水泵",
    "关闭 水泵",
    "恢复 水泵 自动",
    "水泵 开关",
    "打开 水泵 开关",
    "关闭 水泵 开关",
    "开 灯",
    "关 灯",
    "灯 开",
    "灯 关",
    "开 灯带",
    "关 灯带",
    "灯带 开",
    "灯带 关",
    "开 补光 灯",
    "关 补光 灯",
    "打开 补光 灯",
    "关闭 补光 灯",
    "开 补光 带",
    "关 补光 带",
    "打开 补光 带",
    "关闭 补光 带",
    "补光 带 开关",
    "打开 补光 带 开关",
    "关闭 补光 带 开关",
    "恢复 补光 灯 自动",
    "恢复 补光 带 自动",
    "开 风扇",
    "关 风扇",
    "打开 风扇",
    "关闭 风扇",
    "恢复 风扇 自动",
    "开 蜂鸣器",
    "关 蜂鸣器",
    "病虫害",
    "有没有 病虫害",
    "检测 到 病虫害",
    "养护 建议",
    "介绍 视觉 识别",
    "介绍 病虫害 识别",
    "介绍 边缘 计算",
    "介绍 比赛 亮点",
    "介绍 创新 点",
    "介绍 树莓派",
    "介绍 云边 协同",
    "分析 当前 病虫害",
    "当前 视觉 结果",
    "你 能 做 什么",
    "你 调用 什么 模型",
    "你 接入 了 什么 模型",
    "接入 什么 模型",
    "你 用 什么 大 模型",
    "大 模型",
    "模型",
    "[unk]",
]


def compact_text(text: str) -> str:
    text = text.replace("[unk]", "")
    text = re.sub(r"\s+", "", text)
    return text.strip().lower()


def request_json(path: str, payload: dict[str, Any] | None = None, timeout: float = 0.8) -> dict[str, Any]:
    url = BASE_URL + path
    data = None
    headers = {}
    method = "GET"
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
        method = "POST"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))

def request_deepseek_answer(text: str, status: dict[str, Any], vision: dict[str, Any]) -> str | None:
    if not DEEPSEEK_API_KEY:
        return None

    prompt = (
        "你是杰瑞，智慧农业语音助手。请用中文回答，80字以内，口语化。"
        "不要透露密钥。优先结合温湿度、土壤、光照、烟雾、雨滴和病虫害状态。"
    )
    context = {
        "question": text,
        "status": status,
        "vision": vision,
    }
    payload = {
        "model": DEEPSEEK_MODEL,
        "max_tokens": 500,
        "messages": [
            {"role": "user", "content": prompt + "\n当前上下文：" + json.dumps(context, ensure_ascii=False)},
        ],
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "x-api-key": DEEPSEEK_API_KEY,
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "anthropic-version": "2023-06-01",
    }
    url = DEEPSEEK_BASE_URL + "/v1/messages"
    try:
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        with urllib.request.urlopen(req, timeout=18) as resp:
            result = json.loads(resp.read().decode("utf-8", "ignore"))
    except Exception as exc:
        print(f"[DeepSeek] 调用失败: {exc}", flush=True)
        return None

    content = result.get("content")
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
        answer = "".join(parts).strip()
    else:
        answer = str(content or "").strip()
    return answer[:220] if answer else None


class EdgeAgriContext:
    def __init__(self) -> None:
        self.status: dict[str, Any] = {}
        self.vision: dict[str, Any] = {}
        self.last_update = 0.0
        self.lock = threading.Lock()
        self.running = True

    def start(self) -> None:
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self) -> None:
        while self.running:
            next_status: dict[str, Any] = {}
            next_vision: dict[str, Any] = {}
            try:
                next_status = request_json("/api/status", timeout=0.7)
            except Exception:
                pass
            try:
                next_vision = request_json("/api/vision", timeout=0.7)
            except Exception:
                pass

            with self.lock:
                if next_status:
                    self.status = next_status
                    self.last_update = time.time()
                if next_vision:
                    self.vision = next_vision
            time.sleep(2.0)

    def snapshot(self) -> tuple[dict[str, Any], dict[str, Any], float]:
        with self.lock:
            return dict(self.status), dict(self.vision), self.last_update

    def stop(self) -> None:
        self.running = False


def find_executable(name: str) -> str | None:
    local = Path(sys.executable).resolve().parent / name
    if local.exists():
        return str(local)
    return shutil.which(name)


def split_for_speech(text: str) -> list[str]:
    parts = re.split(r"([。！？；])", text)
    chunks: list[str] = []
    current = ""
    for part in parts:
        if not part:
            continue
        current += part
        if part in "。！？；" or len(current) >= 38:
            chunks.append(current.strip())
            current = ""
    if current.strip():
        chunks.append(current.strip())
    return chunks or [text]


def speak(
    text: str,
    tts: str = "edge",
    voice: str = "zh-CN-XiaoxiaoNeural",
    tts_rate: str = "-8%",
    tts_pitch: str = "+2Hz",
) -> None:
    text = text.strip()
    if not text:
        return
    print(f"杰瑞：{text}", flush=True)

    if tts == "none":
        return

    if tts == "edge":
        if speak_edge_tts(text, voice, tts_rate, tts_pitch):
            return
        print("[TTS] edge-tts 未成功播放。为避免机械感，本次不再回退到 espeak。", flush=True)
        return

    speak_fallback(text)


def speak_edge_tts(text: str, voice: str, tts_rate: str, tts_pitch: str) -> bool:
    edge_tts = find_executable("edge-tts")
    ffplay = shutil.which("ffplay")
    if not ffplay:
        print("[TTS] 没有找到 ffplay，无法播放 edge-tts 音频。", flush=True)
        return False

    if edge_tts:
        edge_cmd = [edge_tts]
    else:
        edge_cmd = [sys.executable, "-m", "edge_tts"]

    try:
        subprocess.run(
            edge_cmd + ["--help"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=True,
        )
    except Exception as exc:
        print(f"[TTS] edge-tts 不可用，将不会使用机械备用音: {exc}", flush=True)
        return False

    TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha1((voice + "\n" + tts_rate + "\n" + tts_pitch + "\n" + text).encode("utf-8")).hexdigest()
    media = TTS_CACHE_DIR / f"{digest}.mp3"

    if not media.exists():
        chunks = split_for_speech(text)
        ssml_text = " ".join(chunks)
        try:
            subprocess.run(
                edge_cmd
                + [
                    "--voice",
                    voice,
                    f"--rate={tts_rate}",
                    f"--pitch={tts_pitch}",
                    "--text",
                    ssml_text,
                    "--write-media",
                    str(media),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=30,
                check=True,
            )
        except Exception as exc:
            print(f"[TTS] edge-tts 生成失败，将使用备用播报: {exc}", flush=True)
            return False

    try:
        subprocess.run(
            ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", str(media)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
            check=False,
        )
        return True
    except Exception:
        return False


def speak_fallback(text: str) -> None:
    if shutil.which("espeak-ng"):
        subprocess.run(["espeak-ng", "-v", "zh", "-s", "165", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif shutil.which("espeak"):
        subprocess.run(["espeak", "-v", "zh", "-s", "165", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def first_value(data: dict[str, Any], keys: list[str]) -> Any:
    for key in keys:
        if key in data and data[key] is not None:
            return data[key]
    return None


def fmt_value(value: Any, suffix: str = "") -> str:
    if value is None:
        return "暂无数据"
    if isinstance(value, float):
        value = round(value, 1)
    return f"{value}{suffix}"


def sensors_look_disconnected(status: dict[str, Any]) -> bool:
    temp = first_value(status, ["temp", "temperature"])
    humi = first_value(status, ["humi", "humidity"])
    if temp is not None or humi is not None:
        return False
    light = first_value(status, ["light_value", "light_raw"])
    gas = first_value(status, ["gas_adc", "gas"])
    # The backend may expose safe placeholder values when sensor wiring is absent.
    return light in (None, 0) and gas in (None, 0)


def status_summary(status: dict[str, Any]) -> str:
    if sensors_look_disconnected(status):
        return (
            "当前传感器电路已经断开，所以我不会把接口占位值当成真实环境数据。"
            "等你重新接上传感器后，我会自动读取温度、湿度、土壤、光照、烟雾和雨滴状态。"
        )

    temp = first_value(status, ["temp", "temperature"])
    humi = first_value(status, ["humi", "humidity"])
    soil = first_value(status, ["soil_percent", "soil"])
    light = first_value(status, ["light_value", "light_raw"])
    gas = first_value(status, ["gas_adc", "gas"])
    rain = first_value(status, ["rain_status", "rain"])
    actuators = status.get("actuators") or {}

    rain_text = "有雨滴触发" if rain == 0 else "未检测到雨滴" if rain == 1 else fmt_value(rain)
    opened = [ACTUATOR_NAMES.get(k, k) for k, v in actuators.items() if v]
    opened_text = "当前没有执行器开启" if not opened else "当前开启：" + "、".join(opened)

    return (
        f"当前空气温度{fmt_value(temp, '度')}，空气湿度{fmt_value(humi, '%')}，"
        f"土壤湿度{fmt_value(soil, '%')}，光照值{fmt_value(light)}，烟雾值{fmt_value(gas)}，"
        f"雨滴状态：{rain_text}。{opened_text}。"
    )



def single_sensor_answer(raw: str, status: dict[str, Any]) -> str | None:
    if not status:
        return "我现在暂时读不到传感器数据，请先确认边缘主程序正在运行。"

    temp = first_value(status, ["temp", "temperature"])
    humi = first_value(status, ["humi", "humidity"])
    soil = first_value(status, ["soil_percent", "soil"])
    soil_raw = first_value(status, ["soil_raw"])
    light = first_value(status, ["light_value", "light_raw"])
    gas = first_value(status, ["gas_adc", "gas"])
    rain_status = first_value(status, ["rain_status", "rain"])
    rain_percent = first_value(status, ["rain_percent"])

    if "温度" in raw and "湿度" not in raw:
        return f"现在空气温度是{fmt_value(temp, '度')}。"
    if "空气湿度" in raw or ("湿度" in raw and "土壤" not in raw):
        return f"现在空气湿度是{fmt_value(humi, '%')}。"
    if "土壤" in raw:
        if soil is None:
            return "现在土壤湿度暂无数据。"
        if float(soil) < 30:
            state = "偏干，建议准备灌溉"
        elif float(soil) > 70:
            state = "偏湿，暂时不建议浇水"
        else:
            state = "比较合适"
        raw_text = "" if soil_raw is None else f"，原始值{soil_raw}"
        return f"现在土壤湿度是{fmt_value(soil, '%')}{raw_text}，状态{state}。"
    if "光照" in raw or "亮度" in raw:
        if light is None:
            return "现在光照暂无数据。"
        advice = "偏暗，可以开启补光" if float(light) > 700 else "基本合适"
        return f"现在光照值是{fmt_value(light)}，{advice}。"
    if "烟雾" in raw or "烟感" in raw:
        if gas is None:
            return "现在烟雾数值暂无数据。"
        state = "安全" if float(gas) < 500 else "偏高，请注意安全"
        return f"现在烟雾原始值是{fmt_value(gas)}，状态{state}。"
    if "雨滴" in raw or "下雨" in raw or "雨水" in raw:
        if rain_status == 0:
            state = "检测到湿润或雨滴触发"
        elif rain_status == 1:
            state = "没有检测到雨滴"
        else:
            state = "状态不确定"
        extra = "" if rain_percent is None else f"，雨滴估计值{rain_percent}%"
        return f"现在雨滴状态是：{state}{extra}。"
    return None

def vision_summary(vision: dict[str, Any]) -> str:
    if not vision:
        return "视觉诊断模块暂时没有数据，可能是摄像头未接入，或者 YOLO 服务还在启动。"

    detections = vision.get("detections") or vision.get("objects") or []
    disease = vision.get("disease") or vision.get("label") or vision.get("top_label")
    risk = vision.get("risk") or vision.get("risk_level")
    fps = vision.get("fps")
    err = vision.get("error")

    if err:
        return f"视觉模块反馈：{err}。如果摄像头还没接上，这是正常的。"
    if detections:
        names = []
        for item in detections[:3]:
            if isinstance(item, dict):
                names.append(str(item.get("class") or item.get("name") or item.get("label") or "目标"))
            else:
                names.append(str(item))
        fps_text = "" if fps is None else f"，视觉帧率约{round(float(fps), 1)}"
        risk_text = "" if risk is None else f"，风险等级{risk}"
        return f"YOLO 当前识别到：{'、'.join(names)}{risk_text}{fps_text}。建议结合叶片实物复核。"
    if disease:
        return f"最新视觉诊断为：{disease}，风险等级{risk or '待评估'}。"
    return "YOLO 当前没有发现明显病虫害目标。建议保持巡检，发现叶斑、黄化或虫咬时再重点识别。"


def generate_advice(status: dict[str, Any], vision: dict[str, Any]) -> str:
    temp = first_value(status, ["temp", "temperature"])
    humi = first_value(status, ["humi", "humidity"])
    soil = first_value(status, ["soil_percent", "soil"])
    light = first_value(status, ["light_value", "light_raw"])
    gas_alarm = bool(status.get("gas_alarm_active"))
    suggestions: list[str] = []

    if soil is not None:
        suggestions.append("土壤偏干，优先检查水泵和滴灌。" if float(soil) < 30 else "土壤水分暂时够用。")
    if light is not None:
        suggestions.append("光照偏弱，建议补光。" if float(light) > 700 else "光照条件还可以。")
    if temp is not None and float(temp) >= 30:
        suggestions.append("温度偏高，建议通风降温。")
    if humi is not None and float(humi) >= 60:
        suggestions.append("湿度偏高，病害风险会上升，建议通风。")
    if gas_alarm:
        suggestions.append("烟雾报警已触发，请优先排查安全风险。")
    if vision:
        vtext = vision_summary(vision)
        if "识别到" in vtext or "诊断" in vtext:
            suggestions.append(vtext)

    if not suggestions:
        return "目前数据不足或环境整体平稳。建议保持自动模式，我会继续盯着温度、土壤、光照和病虫害。"
    return "我的建议是：" + " ".join(suggestions)


def simple_math_answer(text: str) -> str | None:
    for cn, num in sorted(CN_NUMBERS.items(), key=lambda item: len(item[0]), reverse=True):
        text = text.replace(cn, str(num))
    normalized = (
        text.replace("加", "+")
        .replace("减", "-")
        .replace("乘以", "*")
        .replace("乘", "*")
        .replace("除以", "/")
        .replace("除", "/")
        .replace("等于", "")
        .replace("多少", "")
        .replace("几", "")
    )
    match = re.search(r"(-?\d+(?:\.\d+)?)\s*([+\-*/])\s*(-?\d+(?:\.\d+)?)", normalized)
    if not match:
        return None
    a = float(match.group(1))
    op = match.group(2)
    b = float(match.group(3))
    if op == "/" and b == 0:
        return "这个不能除以零，我的大脑会冒烟。"
    result = {"+": a + b, "-": a - b, "*": a * b, "/": a / b}[op]
    if result.is_integer():
        result_text = str(int(result))
    else:
        result_text = str(round(result, 4)).rstrip("0").rstrip(".")
    return f"等于{result_text}。"


def local_chat_answer(text: str) -> str | None:
    math_answer = simple_math_answer(text)
    if math_answer:
        return math_answer

    if any(w in text for w in ["讲个笑话", "笑话", "逗我", "好玩"]):
        idx = int(time.time()) % len(JOKES)
        return JOKES[idx]

    if any(w in text for w in ["谢谢", "感谢", "辛苦"]):
        return "不客气。我就在这儿，帮你把园艺系统一点点打磨成能拿出手的作品。"

    if any(w in text for w in ["你叫什么", "名字"]):
        return "我叫杰瑞，是你的本地智慧园艺助手。"

    if any(w in text for w in ["你好吗", "最近怎么样", "状态好吗"]):
        return "我状态不错，语音、项目知识和本地控制脑都在线。现在传感器没接也没关系，我们可以先把交流体验调顺。"

    if any(w in text for w in ["天气", "下雨吗", "外面"]):
        return "我现在是本地离线模式，不能直接查互联网天气。但接入雨滴传感器或联网天气接口后，我就能结合本地数据回答。"

    if any(w in text for w in ["什么是", "解释一下", "介绍一下"]):
        for keywords, answer in LOCAL_KNOWLEDGE:
            if any(k in text for k in keywords):
                return answer

    for keywords, answer in LOCAL_KNOWLEDGE:
        if any(k in text for k in keywords):
            return answer

    if any(w in text for w in ["聊天", "陪我", "随便聊"]):
        return "可以啊。我们可以聊你的比赛作品、园艺养护、YOLO识别，也可以聊怎么把这个系统包装得更像真正的智能园艺机器人。"

    return None


def post_control(actuator: str, mode: str) -> str:
    name = ACTUATOR_NAMES.get(actuator, actuator)
    try:
        result = request_json("/api/control", {"actuator": actuator, "mode": mode, "source": "JERRY_VOICE"}, timeout=1.2)
        ok = result.get("ok", True)
    except urllib.error.HTTPError as exc:
        return f"{name}控制失败，接口返回 {exc.code}。"
    except Exception:
        return f"{name}控制失败，我没有连上本地控制接口。"

    if not ok:
        return f"{name}控制失败：{result.get('message', '未知原因')}。"
    if mode == "ON":
        return f"已为你打开{name}，现在是手动保持开启。"
    if mode == "OFF":
        return f"已为你强制关闭{name}。"
    return f"已将{name}交还给自动规则判断。"


def infer_actuator(text: str) -> str | None:
    if any(w in text for w in ["水泵", "浇水", "灌溉", "喷灌"]):
        return "water_pump"
    if any(w in text for w in ["补光", "光带", "灯带", "紫外线", "灯"]):
        return "light_strip"
    if any(w in text for w in ["风扇", "通风", "降温", "排风"]):
        return "fan"
    if any(w in text for w in ["蜂鸣", "报警器", "警报"]):
        return "buzzer"
    return None


def parse_intent(text: str, ctx: EdgeAgriContext) -> tuple[str, bool]:
    raw = compact_text(text)
    if not raw:
        return "我没有听清楚，可以再说一遍。", False

    status, vision, updated = ctx.snapshot()
    raw = raw.replace("结论", "杰瑞").replace("解瑞", "杰瑞").replace("捷瑞", "杰瑞").replace("杰里", "杰瑞")
    raw = raw.replace("补光灯带", "补光灯").replace("补光带", "补光灯").replace("补光光带", "补光灯").replace("光带", "补光灯").replace("灯带", "补光灯")
    raw = raw.replace("水泵开关", "水泵").replace("补光灯开关", "补光灯").replace("补光带开关", "补光灯")
    raw = raw.replace("水泵打开", "打开水泵").replace("水泵开启", "打开水泵").replace("水泵启动", "打开水泵").replace("水泵开", "打开水泵")
    raw = raw.replace("水泵关闭", "关闭水泵").replace("水泵停止", "关闭水泵").replace("水泵停", "关闭水泵").replace("水泵关", "关闭水泵")
    raw = raw.replace("补光灯打开", "打开补光灯").replace("补光灯开启", "打开补光灯").replace("补光灯开", "打开补光灯")
    raw = raw.replace("补光灯关闭", "关闭补光灯").replace("补光灯停止", "关闭补光灯").replace("补光灯关", "关闭补光灯")
    raw = raw.replace("风扇打开", "打开风扇").replace("风扇开启", "打开风扇").replace("风扇启动", "打开风扇").replace("风扇开", "打开风扇")
    raw = raw.replace("风扇关闭", "关闭风扇").replace("风扇停止", "关闭风扇").replace("风扇停", "关闭风扇").replace("风扇关", "关闭风扇")
    raw = raw.replace("灯打开", "打开补光灯").replace("灯开", "打开补光灯").replace("灯关闭", "关闭补光灯").replace("灯关", "关闭补光灯")
    for wake in ["你好杰瑞", "杰瑞你好", "杰瑞", "jerry"]:
        raw = raw.replace(wake, "")

    if not raw:
        return (
            "你好，我是杰瑞，是运行在树莓派边缘节点上的 AI 智能助手。"
            "我可以实时播报温湿度、土壤、光照、烟雾和雨滴状态，"
            "也可以控制水泵、补光带和风扇，并结合 YOLO 视觉识别和 DeepSeek-V4 Pro 为你提供农业管理建议。"
        ), False

    if any(w in raw for w in ["退出", "结束程序", "再见", "拜拜"]):
        return "好的，杰瑞先退下。需要我的时候再叫我。", True

    if any(w in raw for w in ["你是谁", "你能做什么", "介绍一下你", "你在干嘛"]):
        return (
            "我是杰瑞，运行在树莓派上的本地智慧园艺助手。"
            "我可以读取传感器和 YOLO 结果，控制水泵、补光灯和风扇；复杂问题还可以调用 DeepSeek-V4 Pro 大模型辅助分析。"
        ), False

    if any(w in raw for w in ["项目", "作品", "比赛", "系统"]):
        return (
            "这是 EdgeAgri-Link 云边协同智慧园艺管家机器人。"
            "树莓派负责低延时边缘自治，电脑和手机负责远程总控，视觉模块负责病虫害识别，"
            "我负责语音交互和养护建议。"
        ), False

    if any(w in raw for w in ["模型", "大模型", "调用", "接入", "deepseek", "v4", "四pro", "四 Pro".lower()]):
        return "我接入了最新的 DeepSeek-V4 Pro。作为边缘助手，您可以让我为您进行高效服务。", False

    if any(w in raw for w in ["星期几", "几号", "日期", "时间"]):
        now = datetime.now()
        return f"现在是{now.year}年{now.month}月{now.day}日，{WEEKDAYS[now.weekday()]}，{now.hour}点{now.minute}分。", False

    actuator = infer_actuator(raw)
    if actuator:
        if any(w in raw for w in ["恢复自动", "恢复", "自动", "交给系统"]):
            return post_control(actuator, "AUTO"), False
        if any(w in raw for w in ["强制关闭", "一直关", "禁止", "不要打开", "关闭", "关掉", "停止", "停下", "关"]):
            return post_control(actuator, "OFF"), False
        if any(w in raw for w in ["打开", "开启", "启动", "开一下", "帮我", "开"]):
            return post_control(actuator, "ON"), False
        return f"你想控制{ACTUATOR_NAMES[actuator]}，请说打开、关闭，或者恢复自动。", False

    if any(w in raw for w in ["温度", "湿度", "土壤", "光照", "烟雾", "烟感", "雨滴", "雨水", "下雨", "环境", "状态", "数据", "怎么样"]):
        if not status:
            return "现在我暂时读不到传感器数据，请确认边缘主程序正在运行。", False
        single = single_sensor_answer(raw, status)
        if single:
            return single, False
        return status_summary(status), False

    if any(w in raw for w in ["建议", "怎么办", "分析", "养护", "要不要浇水", "需不需要浇水", "怎么管理"]):
        chat = local_chat_answer(raw)
        if chat:
            return chat, False
        return generate_advice(status, vision), False

    if any(w in raw for w in ["什么是", "解释一下", "介绍一下"]):
        chat = local_chat_answer(raw)
        if chat:
            return chat, False

    if any(w in raw for w in ["病虫害", "病害", "虫害", "叶子", "作物健康", "健康", "识别", "yolo", "摄像头"]):
        return vision_summary(vision), False

    if any(w in raw for w in ["你好", "早上好", "下午好", "晚上好"]):
        return "你好，我是杰瑞。我已经在本地待命，可以帮你看环境、查病虫害，也可以控制设备。", False

    chat = local_chat_answer(raw)
    if chat:
        return chat, False

    cloud = request_deepseek_answer(raw, status, vision)
    if cloud:
        return cloud, False

    stale = "" if updated and time.time() - updated < 8 else "不过我现在的数据可能不是最新的。"
    return f"这个问题我暂时不会深入展开。你可以问我边缘计算、YOLO、MQTT、树莓派、园艺养护，也可以问我调用了什么大模型。{stale}", False


def select_input_device(preferred: int | None = None) -> int | None:
    import sounddevice as sd

    if preferred is not None:
        return preferred
    devices = sd.query_devices()
    candidates: list[tuple[int, int]] = []
    for idx, dev in enumerate(devices):
        if int(dev.get("max_input_channels", 0)) <= 0:
            continue
        name = str(dev.get("name", "")).lower()
        score = 0
        if "usb" in name or "pnp" in name or "microphone" in name or "mic" in name:
            score += 100
        if "pulse" in name or "default" in name:
            score += 10
        candidates.append((score, idx))
    if not candidates:
        return None
    candidates.sort(reverse=True)
    return candidates[0][1]


def listen_once(model: Any, device: int | None, rate: int, max_wait: float = 18.0) -> str:
    import sounddevice as sd
    from vosk import KaldiRecognizer

    q: queue.Queue[bytes] = queue.Queue()

    def callback(indata: bytes, frames: int, time_info: Any, status: Any) -> None:
        if status:
            print(status, flush=True)
        q.put(bytes(indata))

    recognize_rate = 16000
    resample_state = None
    recognizer = KaldiRecognizer(model, recognize_rate, json.dumps(ASR_GRAMMAR, ensure_ascii=False))
    recognizer.SetWords(False)

    noise_samples: list[int] = []
    speech_started = False
    last_voice = time.time()
    started_at = time.time()
    final_parts: list[str] = []
    partial_last = ""

    with sd.RawInputStream(
        samplerate=rate,
        blocksize=max(4000, rate // 4),
        device=device,
        dtype="int16",
        channels=1,
        callback=callback,
    ):
        print("等待你说话...", flush=True)
        while time.time() - started_at < max_wait:
            try:
                data = q.get(timeout=0.3)
            except queue.Empty:
                continue

            if rate != recognize_rate:
                data, resample_state = audioop.ratecv(data, 2, 1, rate, recognize_rate, resample_state)

            rms = audioop.rms(data, 2)
            if not speech_started and time.time() - started_at < 0.8:
                noise_samples.append(rms)
                continue

            noise = int(sum(noise_samples) / len(noise_samples)) if noise_samples else 250
            threshold = max(650, int(noise * 2.0))

            if rms >= threshold:
                if not speech_started:
                    print(f"开始听你说话，RMS={rms} 阈值={threshold}", flush=True)
                speech_started = True
                last_voice = time.time()

            if speech_started:
                if recognizer.AcceptWaveform(data):
                    result = json.loads(recognizer.Result()).get("text", "")
                    if result:
                        print(f"识别片段：{result}", flush=True)
                        final_parts.append(result)
                else:
                    partial = json.loads(recognizer.PartialResult()).get("partial", "")
                    if partial and partial != partial_last:
                        partial_last = partial
                        print(f"识别中：{partial}", flush=True)

                if time.time() - last_voice > 1.20:
                    break
                if time.time() - started_at > 7.0:
                    break

        final = json.loads(recognizer.FinalResult()).get("text", "")
        if final:
            final_parts.append(final)
        return compact_text("".join(final_parts))


def run_text_mode(args: argparse.Namespace, ctx: EdgeAgriContext) -> int:
    if args.text:
        response, should_exit = parse_intent(args.text, ctx)
        speak(response, args.tts, args.voice, args.tts_rate, args.tts_pitch)
        return 0 if not should_exit else 130

    speak("杰瑞本地智能体已启动。你可以输入问题，也可以输入退出。", args.tts, args.voice, args.tts_rate, args.tts_pitch)
    while True:
        try:
            text = input("你：").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        response, should_exit = parse_intent(text, ctx)
        speak(response, args.tts, args.voice, args.tts_rate, args.tts_pitch)
        if should_exit:
            return 0


def run_voice_mode(args: argparse.Namespace, ctx: EdgeAgriContext) -> int:
    from vosk import Model

    if not MODEL_DIR.exists():
        print(f"没有找到 Vosk 中文模型: {MODEL_DIR}", file=sys.stderr)
        return 2

    device = select_input_device(args.device)
    print(f"录音设备: {device if device is not None else '系统默认'}", flush=True)
    print(f"加载本地中文语音模型: {MODEL_DIR}", flush=True)
    model = Model(str(MODEL_DIR))

    speak("你好，我是杰瑞，你的智慧农业语音助手。我可以播报温度、湿度、土壤、光照、烟雾和雨滴状态，也可以控制风扇、补光灯和水泵。", args.tts, args.voice, args.tts_rate, args.tts_pitch)
    while True:
        try:
            text = listen_once(model, device, args.rate)
            print(f"你：{text or '未识别'}", flush=True)
            if not text:
                continue
            response, should_exit = parse_intent(text, ctx)
            speak(response, args.tts, args.voice, args.tts_rate, args.tts_pitch)
            time.sleep(0.12)
            if should_exit:
                return 0
        except KeyboardInterrupt:
            print()
            speak("好的，杰瑞已退出。", args.tts, args.voice, args.tts_rate, args.tts_pitch)
            return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="EdgeAgri Jerry local voice agent")
    parser.add_argument("--voice-mode", action="store_true", help="启用麦克风语音模式")
    parser.add_argument("--text", help="直接测试一句话，不进入循环")
    parser.add_argument("--device", type=int, help="sounddevice 输入设备编号")
    parser.add_argument("--rate", type=int, default=16000, help="录音采样率")
    parser.add_argument("--tts", choices=["edge", "espeak", "none"], default="edge", help="语音播报方式")
    parser.add_argument("--voice", default=os.environ.get("JERRY_EDGE_VOICE", "zh-CN-XiaoxiaoNeural"), help="edge-tts 声音")
    parser.add_argument("--tts-rate", default=os.environ.get("JERRY_TTS_RATE", "-8%"), help="edge-tts 语速，例如 -8% 或 +0%")
    parser.add_argument("--tts-pitch", default=os.environ.get("JERRY_TTS_PITCH", "+2Hz"), help="edge-tts 音调，例如 +2Hz 或 -2Hz")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    ctx = EdgeAgriContext()
    ctx.start()
    time.sleep(0.3)
    try:
        if args.voice_mode:
            return run_voice_mode(args, ctx)
        return run_text_mode(args, ctx)
    finally:
        ctx.stop()


if __name__ == "__main__":
    raise SystemExit(main())
