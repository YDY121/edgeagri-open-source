EdgeAgri smart_farm_project 提交副本

本目录由 /home/pi/smart_farm_project 清理复制生成，原运行工程未修改。

核心入口：
- backend/smart_farm.py：树莓派边缘端主程序
- backend/plant_vision.py：YOLO 视觉识别模块
- backend/jerry_voice_agent.py：AI 语音助手
- frontend/dashboard.html：树莓派本地大屏
- systemd/smart-farm.service：系统服务配置
- backend/models/plant_disease_yolo.pt：YOLO 病害识别模型

已排除：虚拟环境、缓存、备份、日志、历史数据库、临时测试脚本、敏感环境文件。
