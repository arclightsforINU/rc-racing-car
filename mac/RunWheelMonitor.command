#!/bin/zsh
set -e

PROJECT_ROOT="/Volumes/INU_TA/2026-2 Introduction to Creative Design 창의설계입문/wheelMonitor"
VENV="${TMPDIR:-/private/tmp}/wheelmonitor-mac-venv"
PYTHON="$VENV/bin/python"

export PYGAME_HIDE_SUPPORT_PROMPT=1
export SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS=1
export SDL_JOYSTICK_HIDAPI=0
export SDL_AUDIODRIVER=dummy

if [ ! -x "$PYTHON" ]; then
  python3 -m venv "$VENV"
  "$PYTHON" -m pip install -r "$PROJECT_ROOT/mac/requirements.txt"
fi

cd "$PROJECT_ROOT"
exec "$PYTHON" "$PROJECT_ROOT/mac/wheel_monitor_mac_qt.py"
