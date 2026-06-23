#!/bin/bash
cd /home/pi/smart_farm_project/backend || exit 1
.voice-venv/bin/python jerry_voice_agent.py --tts none
