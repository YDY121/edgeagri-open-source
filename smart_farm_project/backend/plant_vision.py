#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import logging
import threading
import time
from collections import Counter, deque
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional


LOGGER = logging.getLogger("smart_farm")



DISPLAY_NAMES_ZH = {
    "Tomato Bacterial Spot": "番茄细菌性斑点病",
    "Tomato Early blight": "番茄早疫病",
    "Tomato Late blight": "番茄晚疫病",
    "Tomato Leaf Mold": "番茄叶霉病",
    "Tomato Septoria leaf spot": "番茄斑枯病",
    "Tomato Spider mites Two-spotted spider mite": "番茄二斑叶螨",
    "Tomato Target Spot": "番茄靶斑病",
    "Tomato Yellow Leaf Curl Virus": "番茄黄化曲叶病毒病",
    "Tomato healthy": "番茄健康叶片",
    "Tomato mosaic virus": "番茄花叶病毒病",
}

@dataclass(frozen=True)
class PlantVisionConfig:
    enabled: bool = True
    model_path: str = "models/plant_disease_yolo.pt"
    fallback_model_path: str = "models/yolov8n.pt"
    image_dir: str = "data/vision"
    camera_index: int = 0
    frame_width: int = 640
    frame_height: int = 480
    interval_seconds: float = 3.0
    inference_size: int = 416
    confidence_threshold: float = 0.20
    max_detections: int = 20
    stream_fps: float = 2.0
    stream_jpeg_quality: int = 80


class PlantVisionWorker:
    """相机采集与 YOLO 推理线程，和传感器控制闭环解耦运行。"""

    DISEASE_KEYWORDS = (
        "disease",
        "blight",
        "rust",
        "mildew",
        "spot",
        "scab",
        "rot",
        "wilt",
        "yellow",
        "leaf curl",
        "病",
        "斑",
        "锈",
        "霉",
        "枯",
        "黄",
        "卷叶",
    )
    PEST_KEYWORDS = (
        "pest",
        "aphid",
        "mite",
        "whitefly",
        "caterpillar",
        "worm",
        "beetle",
        "bug",
        "insect",
        "虫",
        "蚜",
        "螨",
        "蛾",
        "蝇",
    )
    PLANT_KEYWORDS = ("plant", "leaf", "crop", "fruit", "stem", "叶", "植株", "作物")

    def __init__(
        self,
        config: PlantVisionConfig,
        project_root: Path,
        environment_provider: Callable[[], dict[str, Any]],
    ) -> None:
        self.config = config
        self.project_root = project_root
        self.environment_provider = environment_provider
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.lock = threading.Lock()
        self.history: deque[dict[str, Any]] = deque(maxlen=8)
        self.frame_id = 0
        self.model = None
        self.model_path_used = ""
        self.latest = self._empty_result("waiting")
        self.image_dir = self._resolve_path(config.image_dir)
        self.latest_image_path = self.image_dir / "latest.jpg"
        self.latest_jpeg_bytes: Optional[bytes] = None

    def _resolve_path(self, value: str) -> Path:
        path = Path(value)
        if path.is_absolute():
            return path
        return self.project_root / path

    def start(self) -> None:
        if not self.config.enabled:
            self._set_latest(self._empty_result("disabled"))
            return
        if self.thread and self.thread.is_alive():
            return

        self.running = True
        self.thread = threading.Thread(target=self._run_loop, name="PlantVisionWorker", daemon=True)
        self.thread.start()
        LOGGER.info("植物病虫害视觉识别线程已启动")

    def stop(self) -> None:
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=3)

    def get_latest(self) -> dict[str, Any]:
        with self.lock:
            return dict(self.latest)

    def get_latest_jpeg_bytes(self) -> Optional[bytes]:
        with self.lock:
            return self.latest_jpeg_bytes

    def _set_latest(self, payload: dict[str, Any]) -> None:
        with self.lock:
            self.latest = payload

    def _empty_result(self, status: str, message: str = "") -> dict[str, Any]:
        return {
            "enabled": self.config.enabled,
            "status": status,
            "message": message,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "model": self.model_path_used or self.config.model_path,
            "camera": self.config.camera_index,
            "frame_id": self.frame_id,
            "inference_ms": 0.0,
            "detections": [],
            "disease_count": 0,
            "pest_count": 0,
            "plant_count": 0,
            "risk_score": 0,
            "risk_level": "unknown",
            "health_status": "waiting",
            "dominant_problem": "等待识别",
            "stable_classes": [],
            "suggestions": [],
            "annotated_image_url": "/api/vision/latest-image",
            "annotated_stream_url": "/api/vision/stream",
        }

    def _load_model(self) -> bool:
        try:
            from ultralytics import YOLO
        except Exception as exc:
            self._set_latest(
                self._empty_result(
                    "missing_dependency",
                    f"缺少 ultralytics，执行: pip install ultralytics。错误: {exc}",
                )
            )
            LOGGER.warning("植物视觉模块缺少 ultralytics: %s", exc)
            return False

        candidate_paths = [self._resolve_path(self.config.model_path), self._resolve_path(self.config.fallback_model_path)]
        for path in candidate_paths:
            if path.exists():
                self.model_path_used = str(path)
                self.model = YOLO(str(path))
                LOGGER.info("植物视觉 YOLO 模型已加载: %s", path)
                return True

        self._set_latest(
            self._empty_result(
                "missing_model",
                f"未找到模型文件: {candidate_paths[0]} 或 {candidate_paths[1]}",
            )
        )
        LOGGER.warning("未找到植物病虫害 YOLO 模型文件")
        return False

    def _open_camera(self):
        # 树莓派优先使用 Picamera2 读取 IMX219；不可用时回退到 OpenCV 摄像头接口。
        try:
            from picamera2 import Picamera2

            camera = Picamera2()
            camera.configure(
                camera.create_preview_configuration(
                    main={"size": (self.config.frame_width, self.config.frame_height), "format": "RGB888"}
                )
            )
            camera.start()
            time.sleep(1.0)
            return ("picamera2", camera)
        except Exception as exc:
            LOGGER.warning("Picamera2 打开失败，尝试 OpenCV: %s", exc)

        try:
            import cv2

            cap = cv2.VideoCapture(self.config.camera_index)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.frame_width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.frame_height)
            if cap.isOpened():
                return ("opencv", cap)
            cap.release()
        except Exception as exc:
            LOGGER.warning("OpenCV 摄像头打开失败: %s", exc)

        return (None, None)

    def _read_frame(self, camera_type: str, camera):
        if camera_type == "picamera2":
            return camera.capture_array()
        if camera_type == "opencv":
            ok, frame = camera.read()
            return frame if ok else None
        return None

    def _close_camera(self, camera_type: str, camera) -> None:
        try:
            if camera_type == "picamera2":
                camera.stop()
                camera.close()
            elif camera_type == "opencv":
                camera.release()
        except Exception:
            pass

    def _run_loop(self) -> None:
        self.image_dir.mkdir(parents=True, exist_ok=True)

        if not self._load_model():
            return

        camera_type, camera = self._open_camera()
        if camera is None:
            self._set_latest(self._empty_result("camera_error", "摄像头打开失败"))
            return

        try:
            while self.running:
                frame = self._read_frame(camera_type, camera)
                if frame is None:
                    self._set_latest(self._empty_result("camera_error", "读取画面失败"))
                    time.sleep(self.config.interval_seconds)
                    continue

                started = time.time()
                # 单帧推理后生成结构化识别结果，并保存带框标注图供大屏显示。
                result = self.model.predict(
                    source=frame,
                    conf=self.config.confidence_threshold,
                    imgsz=self.config.inference_size,
                    verbose=False,
                    max_det=self.config.max_detections,
                )[0]
                inference_ms = (time.time() - started) * 1000.0
                payload = self._build_result(result, inference_ms)
                self._save_annotated(result)
                self._set_latest(payload)
                time.sleep(self.config.interval_seconds)
        except Exception as exc:
            LOGGER.error("植物视觉识别线程异常: %s", exc)
            self._set_latest(self._empty_result("runtime_error", str(exc)))
        finally:
            self._close_camera(camera_type, camera)

    def _build_result(self, result: Any, inference_ms: float) -> dict[str, Any]:
        self.frame_id += 1
        names = getattr(result, "names", {}) or {}
        detections: list[dict[str, Any]] = []

        boxes = getattr(result, "boxes", None)
        if boxes is not None:
            for box in boxes:
                cls_id = int(box.cls[0].item())
                conf = float(box.conf[0].item())
                xyxy = [round(float(x), 1) for x in box.xyxy[0].tolist()]
                name = str(names.get(cls_id, cls_id))
                category = self._category_for(name)
                detections.append(
                    {
                        "class_id": cls_id,
                        "name": name,
                        "category": category,
                        "confidence": round(conf, 3),
                        "box": xyxy,
                    }
                )

        env = self.environment_provider()
        # 将视觉识别结果与环境数据合并，形成病虫害风险等级和处理建议。
        payload = self._score_result(detections, env)
        payload.update(
            {
                "enabled": True,
                "status": "ok",
                "message": "",
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "model": self.model_path_used,
                "camera": self.config.camera_index,
                "frame_id": self.frame_id,
                "inference_ms": round(inference_ms, 1),
                "detections": detections,
                "annotated_image_url": "/api/vision/latest-image",
                "annotated_stream_url": "/api/vision/stream",
            }
        )
        self.history.append(payload)
        payload["stable_classes"] = self._stable_classes()
        return payload

    def _display_name(self, class_name: str) -> str:
        return DISPLAY_NAMES_ZH.get(str(class_name), str(class_name))

    def _category_for(self, class_name: str) -> str:
        name = class_name.lower()
        if any(key in name for key in self.PEST_KEYWORDS):
            return "pest"
        if any(key in name for key in self.DISEASE_KEYWORDS):
            return "disease"
        if any(key in name for key in self.PLANT_KEYWORDS):
            return "plant"
        return "other"

    def _score_result(self, detections: list[dict[str, Any]], env: dict[str, Any]) -> dict[str, Any]:
        disease = [d for d in detections if d["category"] == "disease"]
        pest = [d for d in detections if d["category"] == "pest"]
        plants = [d for d in detections if d["category"] == "plant"]

        visual_score = 0
        visual_score += min(55, sum(int(d["confidence"] * 35) for d in disease))
        visual_score += min(45, sum(int(d["confidence"] * 30) for d in pest))

        temp = env.get("temp")
        humi = env.get("humi")
        soil = env.get("soil_percent")
        light = env.get("light_value")
        env_score = 0
        if humi is not None and humi >= 75:
            env_score += 10
        if temp is not None and temp >= 30:
            env_score += 8
        if soil is not None and soil <= 25:
            env_score += 8
        if light is not None and light >= 850:
            env_score += 5

        risk_score = max(0, min(100, visual_score + env_score))
        if risk_score >= 70:
            risk_level = "high"
            health_status = "疑似严重病虫害"
        elif risk_score >= 40:
            risk_level = "medium"
            health_status = "疑似轻中度异常"
        elif detections:
            risk_level = "low"
            health_status = "未见明显高风险"
        else:
            risk_level = "none"
            health_status = "未检测到目标"

        dominant = "未检测到病虫害"
        if disease or pest:
            top = max(disease + pest, key=lambda item: item["confidence"])
            dominant = self._display_name(top["name"])

        suggestions = self._suggestions(risk_level, bool(disease), bool(pest), env)
        return {
            "disease_count": len(disease),
            "pest_count": len(pest),
            "plant_count": len(plants),
            "risk_score": risk_score,
            "risk_level": risk_level,
            "health_status": health_status,
            "dominant_problem": dominant,
            "suggestions": suggestions,
        }

    def _suggestions(self, risk_level: str, has_disease: bool, has_pest: bool, env: dict[str, Any]) -> list[str]:
        suggestions: list[str] = []
        if risk_level in {"medium", "high"}:
            suggestions.append("建议人工复核叶片正反面并记录病斑扩散位置")
        if has_disease:
            suggestions.append("疑似病害，优先检查湿度、通风与叶面水分残留")
        if has_pest:
            suggestions.append("疑似虫害，建议检查虫卵、叶背与新梢区域")
        humi = env.get("humi")
        if humi is not None and humi >= 75:
            suggestions.append("空气湿度偏高，适当通风可降低真菌病害风险")
        if not suggestions:
            suggestions.append("当前视觉风险较低，保持巡检")
        return suggestions[:4]

    def _stable_classes(self) -> list[str]:
        # 最近多帧重复出现的病虫害类别作为稳定类别，降低单帧误检影响。
        counter: Counter[str] = Counter()
        for item in self.history:
            for detection in item.get("detections", []):
                if detection.get("category") in {"disease", "pest"}:
                    counter[detection.get("name", "")] += 1
        return [name for name, _ in counter.most_common(5) if name]

    def _save_annotated(self, result: Any) -> None:
        try:
            import cv2

            annotated = result.plot()
            ok, encoded = cv2.imencode(
                ".jpg",
                annotated,
                [int(cv2.IMWRITE_JPEG_QUALITY), int(self.config.stream_jpeg_quality)],
            )
            if ok:
                with self.lock:
                    self.latest_jpeg_bytes = encoded.tobytes()
            cv2.imwrite(str(self.latest_image_path), annotated)
        except Exception as exc:
            LOGGER.debug("保存视觉识别标注图失败: %s", exc)
