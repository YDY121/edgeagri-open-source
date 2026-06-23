源码说明
本目录为基于STM32F407与树莓派5的边缘自治种植管护与YOLO病虫害诊断系统提交源码。
目录说明：
- smart_farm_project：树莓派边缘端工程，包含传感采集、HTTP/MQTT、SQLite、YOLO视觉、语音助手和本地大屏。
- edgeagri-control-platform：电脑端总控平台源码，包含总览大屏、远程控制、历史归档、本地YOLO图片诊断。
- edgeagri-android：安卓移动端源码，包含 MQTT 实时监测、控制下发、历史趋势和用户信息管理。
- material_guard_stm32：STM32F407VGT6 雨水收集与火情安全扩展模块工程，功能包括雨滴检测、舵机开盖、超声波水位、火焰报警和TFT显示。
- stm32_patrol_car：STM32F103C8T6 蓝牙/串口循迹避障智能小车工程，功能包括底盘运动、避障、循迹、水泵控制等。
- models：作品部署使用的 YOLO 植物病害识别模型。
- YOLO_typical_cases：视频演示和答辩用的典型病害图片与标注结果。

