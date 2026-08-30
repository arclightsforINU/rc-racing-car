#!/bin/zsh
set -e
cd "$(dirname "$0")"
VENV="${TMPDIR:-/private/tmp}/wheelmonitor-mac-venv"
python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install -r requirements.txt
PYINSTALLER_CONFIG_DIR=.pyinstaller "$VENV/bin/python" -m PyInstaller \
  --clean \
  --distpath dist \
  --workpath build \
  WheelMonitorMac.spec
echo "Built: mac/dist/WheelMonitorMac.app"
