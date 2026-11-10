#!/bin/zsh
set -e
cd "$(dirname "$0")"
VENV="${TMPDIR:-/private/tmp}/wheelmonitor-mac-venv"
python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install -r requirements.txt
PYINSTALLER_CONFIG_DIR=.pyinstaller "$VENV/bin/python" -m PyInstaller \
  --noconfirm \
  --clean \
  --distpath dist \
  --workpath build \
  WheelMonitorMac.spec

ARCHIVE_DIR="$(mktemp -d "${TMPDIR:-/private/tmp}/wheelmonitor-archive.XXXXXX")"
ditto -c -k --sequesterRsrc --keepParent \
  dist/WheelMonitorMac.app \
  "$ARCHIVE_DIR/WheelMonitorMac.app.zip"
mv -f "$ARCHIVE_DIR/WheelMonitorMac.app.zip" WheelMonitorMac.app.zip
rmdir "$ARCHIVE_DIR"

echo "Built: mac/dist/WheelMonitorMac.app"
echo "Archive: mac/WheelMonitorMac.app.zip"
