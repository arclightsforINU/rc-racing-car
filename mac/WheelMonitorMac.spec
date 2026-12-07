# -*- mode: python ; coding: utf-8 -*-

import os

from pyinstaller_no_lipo import install as install_no_lipo


install_no_lipo()

a = Analysis(
    ['wheel_monitor_mac_qt.py'],
    pathex=[os.path.join(SPECPATH, '..')],
    binaries=[],
    datas=[(os.path.join(SPECPATH, '..', 'carlink', 'sounds', '*.wav'), 'carlink/sounds')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='WheelMonitorMac',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='WheelMonitorMac',
)
app = BUNDLE(
    coll,
    name='WheelMonitorMac.app',
    icon=None,
    bundle_identifier='kr.ac.inu.wheelmonitor.mac',
    info_plist={
        'CFBundleDisplayName': 'WheelMonitorMac',
        'CFBundleName': 'WheelMonitorMac',
        'CFBundleShortVersionString': '1.0.1',
        'CFBundleVersion': '1.0.1',
        'NSHighResolutionCapable': 'True',
    },
)
