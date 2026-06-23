# EdgeAgri 边缘自治种植管护与 YOLO 病虫害诊断系统

本仓库为“基于 STM32F407 与树莓派 5 的边缘自治种植管护与 YOLO 病虫害诊断系统”的开源源码提交版本。项目面向智慧农业场景，组合树莓派边缘端、STM32 控制模块、电脑端总控平台、安卓移动端和本地 YOLO 病虫害识别模型，实现传感采集、设备联动、断网自治、远程监控和视觉诊断。

## 目录结构

| 目录 | 内容 |
| --- | --- |
| `smart_farm_project` | 树莓派边缘端工程，包含传感采集、HTTP/MQTT、SQLite、YOLO 视觉、语音助手和本地大屏。 |
| `edgeagri-control-platform` | 电脑端总控平台源码，包含总览大屏、远程控制、历史归档和本地 YOLO 图片诊断。 |
| `edgeagri-android` | 安卓移动端源码，包含 MQTT 实时监测、控制下发、历史趋势和用户信息管理。 |
| `material_guard_stm32` | STM32F407VGT6 雨水收集与火情安全扩展模块工程。 |
| `stm32_patrol_car` | STM32F103C8T6 蓝牙/串口循迹避障智能小车工程。 |
| `models` | 作品部署使用的 YOLO 植物病害识别模型。 |
| `YOLO_typical_cases` | 演示和答辩用的典型病害图片与标注结果。 |

## 核心功能

- 多源环境感知：温湿度、土壤湿度、光照、烟雾、雨滴等状态采集。
- 边缘自治控制：水泵、补光灯、风扇、蜂鸣器等设备支持自动策略与远程控制。
- YOLO 病虫害诊断：支持植物病害模型本地推理和诊断结果展示。
- 云边协同总控：电脑端总览、历史归档、远程控制、病害事件库和模型展示。
- 移动端监测：安卓端展示实时数据、趋势信息和 MQTT 控制能力。
- STM32 扩展模块：雨水收集、火焰检测、舵机控制、超声波水位和 TFT 状态显示。

## 运行入口

### 树莓派边缘端

主要入口：

```text
smart_farm_project/backend/smart_farm.py
smart_farm_project/backend/plant_vision.py
smart_farm_project/backend/jerry_voice_agent.py
smart_farm_project/frontend/dashboard.html
smart_farm_project/systemd/smart-farm.service
```

详细说明见：

```text
smart_farm_project/README_SUBMIT.txt
```

### 电脑端总控平台

进入目录：

```text
edgeagri-control-platform
```

按该目录 README 说明安装依赖并启动：

```text
start.bat
```

默认本地访问地址：

```text
http://127.0.0.1:8090
```

### 安卓端

安卓工程位于：

```text
edgeagri-android
```

可使用 Android Studio 打开并构建运行。

### STM32 工程

STM32F407 扩展模块：

```text
material_guard_stm32
```

STM32F103 巡逻小车：

```text
stm32_patrol_car
```

可使用 Keil/uVision 打开对应工程文件进行编译和烧录。

## 模型说明

仓库包含作品演示和部署使用的 YOLO 模型文件：

```text
models/plant_disease_yolo.pt
smart_farm_project/backend/models/plant_disease_yolo.pt
smart_farm_project/backend/models/yolov8n.pt
```

语音识别相关模型位于：

```text
smart_farm_project/backend/models/vosk-model-small-cn-0.22
```

## 开源说明

- 本仓库已移除复制产生的重复 `"(1)"` 文件。
- 未提交虚拟环境、缓存、日志、临时文件和本地构建产物。
- 配置中的局域网 IP、默认密码或账号仅用于本地演示，请在实际部署时按现场环境修改。
- 如需接入第三方大模型服务，请通过环境变量配置密钥，不要将真实密钥提交到仓库。

## License

本项目以 MIT License 开源。第三方库、芯片厂商固件库、模型文件和依赖包仍遵循其各自原始许可。
