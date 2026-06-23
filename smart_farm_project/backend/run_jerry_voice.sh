#!/bin/bash
cd /home/pi/smart_farm_project/backend || exit 1
export JERRY_EDGE_VOICE=zh-CN-XiaoxiaoNeural
export JERRY_TTS_RATE=-8%
export JERRY_TTS_PITCH=+2Hz
[ -f /home/pi/smart_farm_project/backend/.jerry_deepseek_env ] && source /home/pi/smart_farm_project/backend/.jerry_deepseek_env
.voice-venv/bin/python jerry_voice_agent.py --voice-mode --device 2 --rate 48000 --tts edge --voice zh-CN-XiaoxiaoNeural --tts-rate=-8% --tts-pitch=+2Hz
