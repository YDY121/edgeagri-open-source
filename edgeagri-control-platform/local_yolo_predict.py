# -*- coding: utf-8 -*-

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from ultralytics import YOLO


MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "plant_disease_yolo.pt"
STATIC_DIR = Path(__file__).resolve().parent / "static"
RESULT_DIR = STATIC_DIR / "local_yolo_results"

LABEL_ZH = {
    "Tomato Bacterial Spot": "番茄细菌性斑点病",
    "Tomato Early blight": "番茄早疫病",
    "Tomato Late blight": "番茄晚疫病",
    "Tomato Leaf Mold": "番茄叶霉病",
    "Tomato Septoria leaf spot": "番茄斑枯病",
    "Tomato Spider mites Two-spotted spider mite": "番茄二斑叶螨",
    "Tomato Target Spot": "番茄靶斑病",
    "Tomato Yellow Leaf Curl Virus": "番茄黄化曲叶病毒",
    "Tomato healthy": "番茄健康",
    "Tomato mosaic virus": "番茄花叶病毒",
}

SUGGESTIONS_ZH = {
    "Tomato Bacterial Spot": [
        "疑似细菌性斑点病，先移除重病叶，避免浇水时水滴飞溅传播。",
        "保持叶面干燥并加强通风，工具接触病叶后要消毒。",
        "若多株连续出现斑点，可考虑使用铜制剂或农用链霉素类药剂，并按当地农技要求用药。",
    ],
    "Tomato Early blight": [
        "疑似早疫病，优先摘除下部老叶和病斑明显叶片，减少病源。",
        "控制湿度，避免叶面长期潮湿；浇水尽量浇根部，不要喷叶面。",
        "可结合百菌清、代森锰锌等保护性药剂轮换防治，注意安全间隔期。",
    ],
    "Tomato Late blight": [
        "疑似晚疫病，传播快，建议立即隔离病株并清理重病叶。",
        "降低棚内湿度并加强通风，夜间结露严重时要重点处理。",
        "需要尽快进行针对性防治，可咨询当地农技人员选择霜霉威、烯酰吗啉等药剂方案。",
    ],
    "Tomato Leaf Mold": [
        "疑似叶霉病，常见于高湿、通风差环境，建议先加强通风降湿。",
        "摘除病叶并带出种植区处理，不要堆在田间。",
        "可配合保护性杀菌剂轮换处理，重点喷施叶背。",
    ],
    "Tomato Septoria leaf spot": [
        "疑似斑枯病，建议清理病叶和田间残体，降低重复侵染。",
        "减少叶片表面潮湿时间，避免密植导致通风不良。",
        "可使用广谱保护性杀菌剂进行预防性处理，并持续观察新叶情况。",
    ],
    "Tomato Spider mites Two-spotted spider mite": [
        "疑似二斑叶螨，先检查叶背是否有细小螨虫或蛛丝。",
        "提高巡检频率，及时摘除虫害严重叶片，避免扩散到相邻植株。",
        "虫口较多时可使用针对螨类的药剂轮换防治，避免单一药剂连续使用导致抗性。",
    ],
    "Tomato Target Spot": [
        "疑似靶斑病，建议摘除明显病斑叶并减少叶面湿度。",
        "保持合理株距和通风，降低叶片互相遮挡造成的潮湿环境。",
        "可结合保护性杀菌剂进行轮换防治，并观察病斑是否继续扩大。",
    ],
    "Tomato Yellow Leaf Curl Virus": [
        "疑似黄化曲叶病毒，建议重点排查粉虱等传毒昆虫。",
        "病毒病植株难以治愈，重病株建议隔离或拔除，避免虫媒传播。",
        "加强防虫网、黄板和粉虱防控，后续选择抗病品种更稳。",
    ],
    "Tomato mosaic virus": [
        "疑似番茄花叶病毒，避免手、剪刀等工具在病健植株间交叉传播。",
        "重病株建议隔离或清除，操作后及时洗手并消毒工具。",
        "病毒病以预防为主，后续注意种子、基质和工具消毒。",
    ],
}

HEALTHY_SUGGESTIONS = [
    "当前图片未检测到明显病虫害，可继续保持正常巡检。",
    "建议定期拍摄叶片正反面，结合温湿度和土壤湿度观察趋势。",
    "如果现场肉眼有异常但模型未检出，请换更清晰、光照更均匀的近距离照片再测。",
]


def classify_counts(names: dict[int, str], class_ids: list[int]) -> tuple[int, int]:
    disease_count = 0
    pest_count = 0
    for class_id in class_ids:
        name = names.get(int(class_id), "").lower()
        if "healthy" in name:
            continue
        if "mite" in name or "spider" in name or "pest" in name:
            pest_count += 1
        else:
            disease_count += 1
    return disease_count, pest_count


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("usage: local_yolo_predict.py <image-path>")

    image_path = Path(sys.argv[1]).resolve()
    if not image_path.exists():
        raise FileNotFoundError(str(image_path))
    if not MODEL_PATH.exists():
        raise FileNotFoundError(str(MODEL_PATH))

    model = YOLO(str(MODEL_PATH))
    started = time.perf_counter()
    results = model.predict(str(image_path), imgsz=640, conf=0.25, verbose=False)
    elapsed_ms = (time.perf_counter() - started) * 1000

    result = results[0]
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    annotated_path = RESULT_DIR / f"{image_path.stem}_result.jpg"
    result.save(filename=str(annotated_path))

    names = {int(k): v for k, v in result.names.items()}
    detections = []
    class_ids = []
    for box in result.boxes:
        class_id = int(box.cls[0].item())
        confidence = float(box.conf[0].item())
        xyxy = [float(x) for x in box.xyxy[0].tolist()]
        class_ids.append(class_id)
        detections.append(
            {
                "class_id": class_id,
                "label": LABEL_ZH.get(names.get(class_id, ""), names.get(class_id, str(class_id))),
                "label_en": names.get(class_id, str(class_id)),
                "confidence": round(confidence, 4),
                "box": [round(x, 2) for x in xyxy],
            }
        )

    disease_count, pest_count = classify_counts(names, class_ids)
    dominant = detections[0]["label"] if detections else "未检测到明显病虫害"
    dominant_en = detections[0].get("label_en") if detections else ""
    risk_score = min(95, int(round(sum(d["confidence"] for d in detections) * 45)))
    if not detections:
        risk_score = 0
    risk_level = "high" if risk_score >= 70 else "medium" if risk_score >= 40 else "low"

    payload = {
        "ok": True,
        "model": str(MODEL_PATH),
        "image": str(image_path),
        "annotated_url": f"/static/local_yolo_results/{annotated_path.name}",
        "inference_ms": round(elapsed_ms, 1),
        "dominant_problem": dominant,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "disease_count": disease_count,
        "pest_count": pest_count,
        "detections": detections,
        "suggestions": SUGGESTIONS_ZH.get(dominant_en, HEALTHY_SUGGESTIONS),
    }
    print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
