#!/bin/zsh
cd "$(dirname "$0")"
VENV="${TMPDIR:-/private/tmp}/wheelmonitor-mac-venv"
python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install -r requirements.txt
"$VENV/bin/python" wheel_monitor_mac_qt.py
